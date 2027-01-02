# Android 客户端（SteamCanvas 壳）

一个极轻的原生安卓壳：`WebView` 直接加载远程站点 <https://steamcanvas.kz.ci/>，
登录态与偏好靠 WebView 的 DOM Storage（localStorage）保留。站点的站内通知
（点赞 / 收藏 / 评论 / 关注 / **新作品 `post_new`**）随页面一并可见，App 内不另做推送。

## 技术栈

- AGP 8.7.3 · Gradle 8.9 · Kotlin 1.9.25
- compileSdk 35 · minSdk 24 · targetSdk 35
- 纯 WebView，无 Compose / 无原生业务逻辑；依赖仅 `androidx.core:core-ktx`

## 目录

| 路径 | 说明 |
|---|---|
| `app/src/main/kotlin/com/steamcanvas/app/MainActivity.kt` | WebView 壳：JS / DOM storage / 宽视口、返回键回退、状态保存；站内链接留壳内，外链交系统浏览器 |
| `app/src/main/AndroidManifest.xml` | 权限（INTERNET）、入口 Activity、主题与图标 |
| `app/src/main/res/` | 应用名 `SteamCanvas`、启动图标、主题 |
| `gradle/libs.versions.toml` | 版本目录 |

站点地址写死在 `MainActivity.START_URL`。

## 构建

环境：JDK 17、Android SDK（`platforms/android-35`、`build-tools/35.0.1`、`platform-tools`）。

```powershell
$env:JAVA_HOME = "C:\path\to\jdk-17"
$env:ANDROID_HOME = "D:\path\to\sdk"
gradle assembleDebug
```

产物：`app/build/outputs/apk/debug/app-debug.apk`（debug 签名）。

> `local.properties`、`app/build/`、`.gradle/` 均不进版本库；本地构建工具链放在仓库外。
> 本机未配 release 签名，上架前需补 keystore 与签名配置。
