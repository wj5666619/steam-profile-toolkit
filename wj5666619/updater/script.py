"""bat 更新脚本生成与启动。

不负责：不下载新版。
调用方：app.shell"""

import os
import subprocess
import sys
from wj5666619.common.runtime import clear_bundle_environment
from wj5666619.version import APP_EXE_NAME

# 当前打包产物名。历史产物名 wj5666619.exe 是品牌改名前的旧名，过渡期间更新器
# 要同时等新、旧两个名字的镜像退出，启动时优先新名、兜底旧名，避免升级后起不来。
CURRENT_EXE_NAME = APP_EXE_NAME + ".exe"
LEGACY_EXE_NAME = "wj5666619.exe"

# PyInstaller 单文件模式会给进程塞一组「运行时坐标」，让子进程复用父进程的解包目录：
#   _PYI_APPLICATION_HOME_DIR = %TEMP%\_MEIxxxxxx
#   _PYI_ARCHIVE_FILE         = 当前 exe 路径
#   _PYI_PARENT_PROCESS_LEVEL
# 更新器 bat 由旧进程拉起，cmd 会继承它们，`start` 出来的新 exe 于是跳过解包，
# 直接去旧实例的 _MEI 目录找 python313.dll。而旧进程一退出，那个目录就被删了——
# 用户看到的正是「Failed to load Python DLL ... 找不到指定的模块」，更新完不重启。
# 手动双击不会出事，因为资源管理器传下来的环境里没有这些变量。


def clean_launch_env():
    """给更新器用的环境变量副本：摘掉 PyInstaller 注入的运行时坐标。"""
    env = dict(os.environ)
    clear_bundle_environment(env)
    return env


def write_updater_script(old_exe, new_exe, pid, bat_path, extra_copies=None):
    """写出独立更新器 bat：等主程序退出 → 备份旧 exe → 新 exe 覆盖 → 重启 → 自删。

    Windows 不允许覆盖正在运行的 exe，必须用独立进程在主程序退出后动手。
    用 .bat 而不是再编一个 updater.exe，零额外体积、PyInstaller 单文件也能用。
    参数用单引号包裹路径里的空格/中文；PID 让脚本只等本程序，不误伤其他实例。

    等待分三步（与安装包模式一致，缺一不可）：
      1. 等主 PID 消失 —— Python 进程退出；
      2. 等新/旧名 exe 镜像全部消失 —— 单文件引导进程比 Python 进程晚退，
         攥着旧 exe 句柄的正是它；只查 PID 会让备份 / 覆盖 copy 失败；
      3. 再空等 2 秒 —— 让文件句柄和 _MEI 解包目录彻底释放。
    extra_copies: [(源路径, 目标路径), ...]，替换 exe 后额外复制的文件。
                  用于外置 ffmpeg —— 老用户升级时把新版 ffmpeg 放进 data/bin/。
    """
    extra_copies = extra_copies or []
    # 最终落盘名：与当前打包产物名一致。品牌改名那一次升级，旧名 exe 要被
    # 新名替代；之后常规迭代 old 与 target 同名，不会触发删旧名。
    target_exe = os.path.join(os.path.dirname(old_exe), CURRENT_EXE_NAME)
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f'set "OLD_EXE={old_exe}"',
        f'set "NEW_EXE={new_exe}"',
        f'set "TARGET_EXE={target_exe}"',
        f'set "OLD_PID={pid}"',
        f'set "NEW_IMG={CURRENT_EXE_NAME}"',
        f'set "OLD_IMG={LEGACY_EXE_NAME}"',
    ]
    # 额外文件用编号环境变量传递，路径里的空格/中文靠 set "X=..." 保护
    for i, (src, dst) in enumerate(extra_copies):
        lines += [f'set "EXTRA_SRC_{i}={src}"', f'set "EXTRA_DST_{i}={dst}"']
    lines += [
        "set /a WAIT_N=0",
        ":wait_loop",
        # 用 tasklist 按 PID 查进程是否还活着；退出后这行查不到，errorlevel=1 就往下走
        'tasklist /FI "PID eq %OLD_PID%" 2>nul | findstr /I /C:"%OLD_PID%" >nul',
        "if errorlevel 1 goto wait_image",
        "ping -n 2 127.0.0.1 >nul",
        "set /a WAIT_N+=1",
        "if %WAIT_N% LSS 60 goto wait_loop",
        # 等了 60 秒还没退出，放弃替换，避免一直挂着
        "goto cleanup_new",
        ":wait_image",
        # 第二步：等新/旧名 exe 镜像全部消失。单文件引导进程比 Python 进程晚退，
        # 攥着旧 exe 句柄的正是它；只查 PID 会让后面的备份 / 覆盖 copy 失败。
        "set /a WAIT_M=0",
        ":wait_image_loop",
        'tasklist /FI "IMAGENAME eq %NEW_IMG%" 2>nul | findstr /I /C:"%NEW_IMG%" >nul',
        "if not errorlevel 1 goto wait_image_next",
        'tasklist /FI "IMAGENAME eq %OLD_IMG%" 2>nul | findstr /I /C:"%OLD_IMG%" >nul',
        "if errorlevel 1 goto settle",
        ":wait_image_next",
        "ping -n 2 127.0.0.1 >nul",
        "set /a WAIT_M+=1",
        "if %WAIT_M% LSS 15 goto wait_image_loop",
        ":settle",
        # 第三步：空等 2 秒，让文件句柄与 _MEI 解包目录彻底释放
        "ping -n 3 127.0.0.1 >nul",
        ":do_replace",
        # 新版没下载完整就不动旧版，绝不把用户弄成打不开
        'if not exist "%NEW_EXE%" goto cleanup_new',
        'if not exist "%OLD_EXE%" goto cleanup_new',
        'copy /Y "%OLD_EXE%" "%OLD_EXE%.bak" >nul 2>&1',
        'copy /Y "%NEW_EXE%" "%TARGET_EXE%" >nul 2>&1',
        'if errorlevel 1 goto restore_backup',
        # 品牌改名迁移：新名落盘成功后才删旧名；同名迭代时二者相同，不重复删除
        'if /I not "%OLD_EXE%"=="%TARGET_EXE%" del "%OLD_EXE%" >nul 2>&1',
        # 外置资源（ffmpeg）：目标目录可能不存在，先建再复制；源文件不存在就跳过
        'for %%D in ("%TARGET_EXE%") do cd /d "%%~dpD"',
    ]
    for i, (src, dst) in enumerate(extra_copies):
        dst_dir = os.path.dirname(dst)
        lines += [
            f'if not exist "%EXTRA_SRC_{i}%" goto extra_{i}_done',
            f'if not exist "{dst_dir}" mkdir "{dst_dir}" >nul 2>&1',
            f'copy /Y "%EXTRA_SRC_{i}%" "%EXTRA_DST_{i}%" >nul 2>&1',
            f':extra_{i}_done',
        ]
    lines += [
        # 从旧 exe 所在目录启动，保证 data 外置资源路径正确。
        # 起之前先摘掉 PyInstaller 的运行时坐标（见 clean_launch_env 的说明），
        # 这里再清一遍是双保险：老版本生成的 bat 已经发出去了，改不了。
        'set "_PYI_APPLICATION_HOME_DIR="',
        'set "_PYI_ARCHIVE_FILE="',
        'set "_PYI_PARENT_PROCESS_LEVEL="',
        'set "_PYI_SPLASH_IPC="',
        'set "_MEIPASS"=',
        'set "_MEIPASS2"=',
        'start "" "%TARGET_EXE%"',
        'del "%OLD_EXE%.bak" >nul 2>&1',
        "goto cleanup_new",
        ":restore_backup",
        'if exist "%OLD_EXE%.bak" copy /Y "%OLD_EXE%.bak" "%OLD_EXE%" >nul 2>&1',
        'if /I not "%OLD_EXE%"=="%TARGET_EXE%" del "%TARGET_EXE%" >nul 2>&1',
        "goto cleanup_new",
        ":cleanup_new",
        'del "%NEW_EXE%" >nul 2>&1',
        # 清理下载的外置资源临时文件
    ]
    for i, (src, dst) in enumerate(extra_copies):
        lines.append(f'del "%EXTRA_SRC_{i}%" >nul 2>&1')
    lines.append('del "%~f0" >nul 2>&1')
    # 用 CRLF：cmd 对只带 LF 的 bat 解析 goto 标签时并不可靠（与安装包脚本一致）
    with open(bat_path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
    return bat_path




def launch_updater(old_exe, new_exe, extra_copies=None):
    """生成并启动独立更新器，随后主程序即可退出。返回 bat 路径或 None。"""
    import tempfile
    try:
        old_exe = os.path.abspath(old_exe)
        new_exe = os.path.abspath(new_exe)
        bat = os.path.join(tempfile.gettempdir(),
                           f"steam_toolbox_updater_{os.getpid()}.bat")
        write_updater_script(old_exe, new_exe, os.getpid(), bat, extra_copies)
        # STARTF_USESHOWWINDOW + SW_HIDE 让 bat 静默运行，不弹黑框
        creation = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
        startup = None
        if sys.platform == "win32":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0  # SW_HIDE
        subprocess.Popen(["cmd", "/c", bat], creationflags=creation,
                         startupinfo=startup, env=clean_launch_env(),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return bat
    except Exception:
        return None


# ------------------------------------------------------------ 安装包模式 ----
# 1.0 的自动更新只会「把下载物改名顶替 wj5666619.exe」，碰上 Inno 安装包是错的：
# 顶替成功也只是启动了个安装向导（用户一取消就没程序可开），顶替失败则静默退出，
# 用户看到的就是「进度条走完，窗口消失，什么都没发生」。
# 1.1 起按下载物类型分流：安装包交给 /VERYSILENT 静默安装，裸 exe 才走顶替。

INNO_MAGIC = b"Inno Setup Setup Data"


def is_inno_setup(path):
    """判断下载物是不是 Inno Setup 安装包。

    不看扩展名（下载后统一叫 SteamCanvas_new.exe）。Inno 把 setup.e32 编进
    exe 头部，里面带 "Inno Setup Setup Data (6.x)" 标记（实测在 0.7 MB 处），
    所以读前 8 MB 就够，不用整读 100 MB。
    """
    try:
        if os.path.getsize(path) < 64 * 1024:
            return False
        with open(path, "rb") as f:
            head = f.read(8 * 1024 * 1024)
        return INNO_MAGIC in head
    except Exception:
        return False


def write_installer_script(setup_exe, install_dir, pid, bat_path,
                           updater_log, install_log):
    """写出「等程序退出 → 静默跑安装包 → 把程序开回来」的 bat。

    与 write_updater_script 的区别：不动 exe 文件，交给安装包自己装，
    这样 data/、字体、内置扩展才会一起到位（顶替 exe 装不了这些）。

    三重等待，缺一不可：
      1. 等主 PID 消失 —— Python 进程退出；
      2. 等新/旧名的 exe 镜像全部消失 —— PyInstaller 单文件模式的引导进程
         比 Python 进程晚退出几百毫秒，攥着 exe 句柄的正是它；
      3. 再空等 2 秒 —— 让文件句柄和 _MEI 解包目录彻底释放。
    少了第 2、3 步，安装包会因为「文件被占用」直接失败，这正是 1.0 的死法。
    """
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f'set "SETUP={setup_exe}"',
        f'set "TARGET={install_dir}"',
        f'set "OLD_PID={pid}"',
        f'set "LOG={updater_log}"',
        f'set "NEW_EXE={CURRENT_EXE_NAME}"',
        f'set "OLD_EXE={LEGACY_EXE_NAME}"',
        'echo [%DATE% %TIME%] updater start >> "%LOG%"',
        "set /a WAIT_N=0",
        ":wait_pid",
        'tasklist /FI "PID eq %OLD_PID%" 2>nul | findstr /I /C:"%OLD_PID%" >nul',
        "if errorlevel 1 goto wait_image",
        "ping -n 2 127.0.0.1 >nul",
        "set /a WAIT_N+=1",
        "if %WAIT_N% LSS 60 goto wait_pid",
        'echo [%DATE% %TIME%] wait pid timeout >> "%LOG%"',
        ":wait_image",
        "set /a WAIT_M=0",
        ":wait_image_loop",
        'tasklist /FI "IMAGENAME eq %NEW_EXE%" 2>nul | findstr /I /C:"%NEW_EXE%" >nul',
        "if not errorlevel 1 goto wait_image_next",
        'tasklist /FI "IMAGENAME eq %OLD_EXE%" 2>nul | findstr /I /C:"%OLD_EXE%" >nul',
        "if errorlevel 1 goto settle",
        ":wait_image_next",
        "ping -n 2 127.0.0.1 >nul",
        "set /a WAIT_M+=1",
        "if %WAIT_M% LSS 15 goto wait_image_loop",
        'echo [%DATE% %TIME%] wait image timeout >> "%LOG%"',
        ":settle",
        "ping -n 3 127.0.0.1 >nul",
        'if not exist "%SETUP%" goto reopen',
        'echo [%DATE% %TIME%] run setup >> "%LOG%"',
        '"%SETUP%" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NOCANCEL '
        '/CLOSEAPPLICATIONS /DIR="%TARGET%" /LOG="' + install_log + '"',
        'echo [%DATE% %TIME%] setup exit=%ERRORLEVEL% >> "%LOG%"',
        ":reopen",
        # 起之前先摘掉 PyInstaller 的运行时坐标，否则新 exe 会去旧实例已删除的
        # _MEI 目录找 python313.dll，弹「Failed to load Python DLL」而不启动。
        # 见 clean_launch_env 的说明；这里清一遍是双保险。
        'set "_PYI_APPLICATION_HOME_DIR="',
        'set "_PYI_ARCHIVE_FILE="',
        'set "_PYI_PARENT_PROCESS_LEVEL="',
        'set "_PYI_SPLASH_IPC="',
        'set "_MEIPASS"=',
        'set "_MEIPASS2"=',
        # 装没装成都要把程序开回来：开回来是旧版至少还能用，
        # 比「点完更新窗口就消失、桌面什么都没有」强得多。
        'if exist "%TARGET%\\%NEW_EXE%" start "" "%TARGET%\\%NEW_EXE%"',
        'if not exist "%TARGET%\\%NEW_EXE%" if exist "%TARGET%\\%OLD_EXE%" start "" "%TARGET%\\%OLD_EXE%"',
        'echo [%DATE% %TIME%] reopened >> "%LOG%"',
        'del "%SETUP%" >nul 2>&1',
        'del "%~f0" >nul 2>&1',
    ]
    # 用 CRLF：cmd 对只带 LF 的 bat 解析 goto 标签时并不可靠
    with open(bat_path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
    return bat_path


def launch_installer(setup_exe, install_dir, pid=None):
    """生成并启动静默安装更新器，随后主程序即可退出。返回 bat 路径或 None。

    日志写到 %TEMP%\\wj5666619_updater.log（更新器自记）与
    %TEMP%\\wj5666619_install.log（Inno 安装包自记），出问题先看这两个文件。
    """
    import tempfile
    try:
        setup_exe = os.path.abspath(setup_exe)
        install_dir = os.path.abspath(install_dir)
        temp = tempfile.gettempdir()
        bat = os.path.join(temp, f"wj5666619-installer_{os.getpid()}.bat")
        updater_log = os.path.join(temp, "wj5666619_updater.log")
        install_log = os.path.join(temp, "wj5666619_install.log")
        write_installer_script(setup_exe, install_dir, pid or os.getpid(),
                               bat, updater_log, install_log)
        creation = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW
        startup = None
        if sys.platform == "win32":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0  # SW_HIDE
        subprocess.Popen(["cmd", "/c", bat], creationflags=creation,
                         startupinfo=startup, env=clean_launch_env(),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return bat
    except Exception:
        return None
