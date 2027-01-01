// Pages Function：代理 Steam 商店搜索，规避浏览器跨域；不持有 Steam Web API Key。
// 路由：GET /api/games?term=<关键词>

function json(obj, status){
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": "public, max-age=3600"
    }
  });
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
  const url = new URL(request.url);
  const term = (url.searchParams.get("term") || "").trim();
  if(!term) return json({ items: [] }, 400);

  const target = "https://store.steampowered.com/api/storesearch/?term=" +
    encodeURIComponent(term) + "&l=schinese&cc=cn&count=8";

  try{
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 10000);
    const r = await fetch(target, {
      headers: { "Accept-Language": "zh-CN", "User-Agent": "SteamCanvas/1.0" },
      signal: ctrl.signal,
      cf: { cacheTtl: 3600, cacheEverything: true }
    });
    clearTimeout(timer);
    if(!r.ok) return json({ error: "Steam 搜索失败 (" + r.status + ")" }, 502);
    const data = await r.json();
    const items = (data.items || []).map(function(it){
      return { id: it.id, name: it.name, image: it.tiny_image || it.large_image || "" };
    });
    return json({ items });
  }catch(e){
    return json({ error: "搜索服务暂不可用" }, 502);
  }
}
