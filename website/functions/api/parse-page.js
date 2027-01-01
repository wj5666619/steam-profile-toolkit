// Pages Function：抓取第三方网页，批量提取其中的成就 / 物品图标，规避浏览器跨域。
// 路由：GET /api/parse-page?url=<网页或图片链接>
// 说明：仅做静态 HTML 内 <img>/背景图提取；JS 动态渲染 / Cloudflare 挑战页抓不到，需按具体页面补规则。

const MAX_ITEMS = 60;
const MAX_BODY = 1_000_000;          // 网页正文上限 1MB
const FETCH_TIMEOUT = 10_000;
const IMG_EXT = /\.(png|jpe?g|webp|gif)(\?|#|$)/i;
// Steam 成就 / 物品 / 经济 CDN 图标路径，提取后优先排序
const ACH_RE = /(steamcommunity|steamstatic|akamaihd|fastly)\.(com|net|com\.cn)\/[^"' ]*(achievements|items|economy)\/[^"' ]+/i;
// 站点框架装饰资源（logo / 菜单 / 按钮 / 样式图标），不作为素材
const UI_RE = /\/(public\/shared\/images|responsive|css|skins?)\//i;
// 内网 / 本地 / 链路本地 / 保留网段：代理时一律禁止访问，防 SSRF
const PRIVATE_HOST = /^(localhost|.*\.local|.*\.localhost|127\.|0\.0\.0\.0|10\.|192\.168\.|169\.254\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.|192\.0\.0\.|198\.51\.100\.|203\.0\.113\.|::1|fc|fd|fe[89ab]|ff[0-9a-f])/i;

function isPrivateHost(host){
  if(!host) return false;
  const h = host.replace(/^\[|\]$/g, "").toLowerCase(); // 去掉 IPv6 字面量两侧方括号
  return PRIVATE_HOST.test(h);
}
// 浏览器 UA / 头，降低被反爬误判为爬虫的概率（Cloudflare JS 挑战仍需浏览器环境，服务端无法通过）
const BROWSER_HEADERS = {
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
  "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
  "Referer": "https://store.steampowered.com/"
};

function json(obj, status){
  const ok = (status || 200) === 200;
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": ok ? "public, max-age=300" : "no-store, no-cache"
    }
  });
}

function nameFromUrl(u){
  const p = (u.pathname || "").split("/").pop() || "图标";
  let name = p.replace(/\.[^.]+$/, "");
  try { name = decodeURIComponent(name); } catch(_){}
  return name || "图标";
}

export async function onRequestOptions(){
  return new Response(null, {
    headers: {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type"
    }
  });
}

export async function onRequestGet(context){
  const { request } = context;
  const reqUrl = new URL(request.url);
  const raw = (reqUrl.searchParams.get("url") || "").trim();
  if(!raw) return json({ items: [] }, 400);
  if(raw.length > 2048) return json({ error: "链接过长" }, 400);

  let target;
  try { target = new URL(raw); }
  catch(_){ return json({ error: "链接格式不正确" }, 400); }

  if(!/^https?:$/.test(target.protocol)) return json({ error: "仅支持 http/https 链接" }, 400);
  const host = (target.hostname || "").toLowerCase();
  if(isPrivateHost(host)) return json({ error: "不支持内网或本地地址" }, 400);

  // 目标本身就是图片直链：直接返回单条
  if(IMG_EXT.test(target.pathname)){
    return json({ items: [{ name: nameFromUrl(target), icon: target.toString() }] });
  }

  let html = "";
  try {
  let r;
  let hopUrl = target.toString();
  let finalUrl = hopUrl;
  let hops = 0;
  while(true){
    let resp;
    try {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT);
      resp = await fetch(hopUrl, {
        headers: BROWSER_HEADERS,
        redirect: "manual",
        signal: ctrl.signal,
        cf: { cacheTtl: 300 }
      });
      clearTimeout(timer);
    } catch(e){
      const msg = (e && e.name === "AbortError")
        ? "站点响应超时，请稍后重试或改用图片直链"
        : "站点无法连接，可改用图片直链";
      return json({ error: msg }, 502);
    }
    // 手动跟随重定向：每一跳都复查协议与目标主机，防止公网站点 302 跳到内网/元数据地址
    if(resp.status >= 300 && resp.status < 400 && resp.headers.get("location")){
      let next;
      try { next = new URL(resp.headers.get("location"), new URL(hopUrl)); }
      catch(_){ return json({ error: "跳转地址无效" }, 502); }
      if(!/^https?:$/.test(next.protocol)) return json({ error: "跳转目标仅支持 http/https" }, 400);
      if(isPrivateHost((next.hostname || "").toLowerCase())) return json({ error: "目标指向内网或本地地址，已拦截" }, 400);
      hops += 1;
      if(hops >= 4) return json({ error: "跳转次数过多" }, 502);
      hopUrl = next.toString();
      finalUrl = hopUrl;
      continue;
    }
    r = resp;
    break;
  }

  if(!r.ok){
    if(r.status === 403 || r.status === 429 || r.status === 503){
      return json({ error: "站点开启了反爬保护，自动抓取被拦截；请在新窗口打开站点，复制图标直链粘贴到上方输入框" }, 502);
    }
    return json({ error: "上游站点返回错误 (" + r.status + ")" }, 502);
  }

  let body = "";
  try {
    body = await r.text();
  } catch(e){
    return json({ error: "页面内容读取失败，可改用图片直链" }, 502);
  }
  html = body.length > MAX_BODY ? body.slice(0, MAX_BODY) : body;
  if(!/html|xml|text/.test(r.headers.get("content-type") || "") && !/<img/i.test(html)){
    return json({ error: "页面不是可解析的网页" }, 415);
  }

  const cands = new Map();
  const push = (u) => {
    if(!u) return;
    u = String(u).trim().replace(/^['"]|['"]$/g, "");
    if(!u || u.startsWith("data:") || u.startsWith("javascript:")) return;
    let abs;
    try { abs = new URL(u, finalUrl).toString(); } catch(_){ return; }
    if(!IMG_EXT.test(abs)) return;
    if(UI_RE.test(abs)) return;
    if(!cands.has(abs)){
      const au = new URL(abs);
      cands.set(abs, { name: nameFromUrl(au), icon: abs, ach: ACH_RE.test(abs) });
    }
  };

  let m;
  const imgRe = /<img[^>]*>/gi;
  while((m = imgRe.exec(html))){
    const tag = m[0];
    let s = /\ssrcset=["']([^"']+)["']/i.exec(tag);
    if(s) push(s[1].split(",")[0].trim());
    s = /\ssrc=["']([^"']+)["']/i.exec(tag);
    if(s) push(s[1]);
    s = /\sdata-src=["']([^"']+)["']/i.exec(tag);
    if(s) push(s[1]);
  }
  const bgRe = /url\(["']?([^"')]+)["']?\)/gi;
  while((m = bgRe.exec(html))) push(m[1]);

  let items = [...cands.values()];
  items.sort((a, b) => (b.ach ? 1 : 0) - (a.ach ? 1 : 0));
  items = items.slice(0, MAX_ITEMS).map(({ name, icon }) => ({ name, icon }));
  return json({ items });
  } catch(e){
    return json({ error: "页面解析失败，可改用图片直链或手动上传" }, 502);
  }
}
