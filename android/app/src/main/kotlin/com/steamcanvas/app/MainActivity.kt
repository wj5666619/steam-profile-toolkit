package com.steamcanvas.app

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.KeyEvent
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient

/**
 * SteamCanvas 安卓壳：WebView 加载远程站点 https://steamcanvas.kz.ci/ 。
 * 登录态 / 偏好靠 WebView DOM Storage（localStorage）保留，不做本地缓存离线包。
 * 站内链接留在壳内打开；GitHub / 电报 / 邮箱等外链交给系统浏览器。
 */
class MainActivity : Activity() {

    private lateinit var web: WebView

    companion object {
        private const val START_URL = "https://steamcanvas.kz.ci/"
        private const val SITE_HOST = "steamcanvas.kz.ci"
    }

    private fun isInternal(url: Uri): Boolean {
        val host = url.host ?: return false
        return host == SITE_HOST || host.endsWith(".$SITE_HOST")
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        web = WebView(this)
        setContentView(web)

        val s: WebSettings = web.settings
        s.javaScriptEnabled = true
        s.domStorageEnabled = true
        s.cacheMode = WebSettings.LOAD_DEFAULT
        s.useWideViewPort = true
        s.loadWithOverviewMode = true
        s.setSupportZoom(false)
        s.builtInZoomControls = false
        s.mediaPlaybackRequiresUserGesture = true
        // 远程站点为 https，不开放本地文件协议访问
        s.allowFileAccess = false
        s.allowContentAccess = false

        web.webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(
                view: WebView?, request: WebResourceRequest?
            ): Boolean {
                val url = request?.url ?: return false
                if (isInternal(url)) return false
                // 外链 / mailto / tel 等交给系统处理
                return try {
                    startActivity(Intent(Intent.ACTION_VIEW, url))
                    true
                } catch (_: Exception) {
                    false
                }
            }
        }
        web.webChromeClient = object : WebChromeClient() {
            // target=_blank 的新窗口在当前 WebView 内打开
            override fun onCreateWindow(
                view: WebView?, isDialog: Boolean, isUserGesture: Boolean,
                resultMsg: android.os.Message?
            ): Boolean {
                val newView = WebView(this@MainActivity)
                val transport = resultMsg?.obj as? android.webkit.WebView.WebViewTransport
                transport?.webView = newView
                resultMsg?.sendToTarget()
                return true
            }
        }

        if (savedInstanceState == null) {
            web.loadUrl(START_URL)
        } else {
            web.restoreState(savedInstanceState)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        web.saveState(outState)
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent?): Boolean {
        if (keyCode == KeyEvent.KEYCODE_BACK && web.canGoBack()) {
            web.goBack()
            return true
        }
        return super.onKeyDown(keyCode, event)
    }
}
