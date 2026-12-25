# SteamCanvas

一个简单、强大的 Steam 个人主页美化工具：把背景图 / 视频 / GIF 加工成可上传到 Steam 展柜的素材。

> 本地运行的桌面工具箱，覆盖背景切割、GIF 压缩、五等分展柜、AI 抠图、批量获取背景与一键上传；采用 MIT 许可分发。

## 功能模块

| 模块 | 说明 |
|---|---|
| 作图坊 | AI 智能抠图（BiRefNet）、唱片 / CD 动画模板、图层与蒙版、贴图编辑、GIF 模板创作 |
| 背景切割 | 对齐 steam.design 的四种切片，静态走 Pillow、动态走 ffmpeg |
| 压缩 / 转换 GIF | 保持原始尺寸，按帧率 + 颜色数压缩，可转 GIF |
| 切割五等分 | 770×449 画布一次切 5 段展柜 GIF，最高画质 |
| 获取 Steam 背景 | 粘贴 CDN / steam.design / 网易云 / QQ 音乐链接，批量抓取封面背景 |
| 上传与管理 | Selenium 自动化上传艺术作品 / 创意工坊 / 指南；可批量预览、删除自己的作品 |

## 功能与改进

- 内置外置大资产（ffmpeg、BiRefNet 抠图模型），开箱即可运行，无需再手动搬运。
- 环境自检纳入抠图模型、onnxruntime、本机浏览器（Chrome / Edge）的到位检查。
- 抠图缺模型或缺运行库时，给出可照着处理的中文提示，不再抛底层异常。
- 启动时自动检查更新默认关闭，可在「设置 → 检查更新」里打开；偏好持久化到 `data/settings.json`。
- 依赖拆分为运行 / 打包两份，提供一键建环境脚本与启动器。

## 从源码运行

环境要求：Windows x64、Python 3.13。

**方式一：一键脚本（推荐）**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_env.ps1
```

然后双击 `启动.bat`，或在项目根目录执行：

```powershell
.venv\Scripts\python.exe wj5666619_app.py
```

**方式二：手动建环境**

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe wj5666619_app.py
```

### 外置大资产

以下两个文件体积较大，不进 Git 仓库，随公开版安装包提供；本仓库已随附一份，全新克隆时可从公开版安装目录复制到相同路径：

| 文件 | 用途 |
|---|---|
| `data/bin/ffmpeg.exe` | 媒体探测、转码、五等分一次编码 |
| `data/resource/birefnet-lite-768.onnx` | 智能抠图主体分割模型 |

## 自检

```powershell
python wj5666619_app.py --selftest-env    # 环境 / 路径 / ffmpeg / 模型 / 浏览器，毫秒级、不联网
python wj5666619_app.py --selftest-net    # 追加代理与三个素材站点连通性
python wj5666619_app.py --selftest        # 追加 Selenium 驱动与扩展加载检查（较慢）
```

## 打包

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.venv\Scripts\python.exe -m PyInstaller wj5666619.spec --noconfirm --clean
```

安装包使用 `installer/wj5666619.iss`（Inno Setup 6），从 `dist/` 取主程序。

## 已知边界

- 官网设模板广场 / 作品广场 / Steam 背景三个板块；当前未接后端时以 GitHub Issues 作品墙过渡，收录主页成品图 / GIF 与模板包，投稿通过仓库 Issue 提交。后端（Supabase）开通后将支持站内注册登录、上传、点赞、收藏与评论，结构见 `website/supabase/`。本地切割、创作、上传不受网络影响。
- 上传与作品管理依赖本机 Chrome 或 Edge，并需在浏览器内登录 Steam。
- 更新源默认指向项目发布地址；可在 `data/update.json` 修改，或在设置里关闭自动检查。

## 仓库与许可

- 源码仓库：[wj5666619/steam-profile-toolkit](https://github.com/wj5666619/steam-profile-toolkit)
- GitHub 主页：[github.com/wj5666619](https://github.com/wj5666619/)
- 许可：[MIT](LICENSE)（BiRefNet 模型许可证见 `data/resource/BiRefNet-LICENSE.txt`）
