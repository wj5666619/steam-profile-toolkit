# 第三方组件与许可

本项目自身代码以 [MIT](../LICENSE) 发布。以下是它依赖/附带的第三方部分，
各自的许可与义务不同，二次分发时请一并遵守。

## PySide6 (Qt for Python) — LGPL-3.0

- 官网：https://www.qt.io/qt-for-python
- 许可全文：https://www.gnu.org/licenses/lgpl-3.0.html
- 本项目用法：**动态链接**调用 Qt 库，未修改 Qt 源码。
- 义务：分发二进制（安装包）时需附许可声明，并允许用户替换 Qt 库。
  本项目把 PySide6 随 exe 一起打包，未做静态合并；如需严格合规，
  可在安装包内附带本目录与 LGPL 原文，并在文档中说明 Qt 版本。
- 开发态由 `pip install PySide6` 安装，用户可自行升级/替换。

## ffmpeg — LGPL-2.1+

- 官网：https://ffmpeg.org/
- 许可全文：https://ffmpeg.org/legal.html
- 本项目用法：作为**独立可执行文件**调起（`subprocess`），不链接其库、不修改源码，
  因此不传染本项目代码。
- 分发方式：`data/bin/ffmpeg.exe` 由安装包单独附带，**仓库中不含**。

## Inno Setup 简体中文翻译 — MIT

- 文件：`installer/ChineseSimplified.isl`
- 来源：https://github.com/kira-96/Inno-Setup-Chinese-Simplified-Translation
- 原作者：Kira。仅在打包安装包时被 ISCC 读取，不进入最终程序。

## 山海夏日烟火体（ShanHaiXiaRiYanHuoW-2.ttf）— 作者开源发布
- 文件：`data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf`（5.0 MB）
- 用途：主界面标题字体，程序启动时扫描 `data/resource/fonts/` 下第一个字体文件注册，
  不依赖具体文件名，换成 Noto Sans SC / 思源黑体等同样可用。
- 分发：自 v1.0 起随仓库与安装包一起分发。字体本身由作者以开源许可发布，
  版权归字体作者，本项目只做打包分发，不主张任何权利。
- 如果作者对再分发另有要求，请开 issue，我会立刻移除并改用 OFL 字体。

## Steam GIF Uploader 扩展 — 第三方，未修改，随包分发

- 目录：`data/resource/extension/steam-gif-uploader/`（21 个文件，2.8 MB，解压态）
- 版本：5.3.5，与 Chrome 应用商店发布版逐文件一致（`SHA256SUMS.txt` 可校验，
  只有 `manifest.json` 的排版和 `key` / `update_url` 字段被浏览器追加过）
- 商店页：https://chromewebstore.google.com/detail/jeoaabmjgoolmbhimhimihpkcmdhhlaj
- 上游源码与说明：https://github.com/AeroGX/steam-gif-uploader
- 联系作者：support@steamprofile.io
- 本项目用法：**原样分发，一个字节都没改**。上传创意工坊时由 Selenium 以
  「加载已解压的扩展」方式载入，驱动扩展在 Steam Chat 页注入的上传器。
  我们只调用它，不打包进 exe，也不修改其行为。
- 版权归原作者。上游仓库目前**没有 LICENSE 文件**，所以这里不主张任何授权，
  只做「为了功能可用而附带」的说明。
- 如果原作者不希望被再分发：删掉 `data/resource/extension/steam-gif-uploader/`
  并开 issue，我会立刻移除；代价是工坊上传要用户自己去商店装扩展。
