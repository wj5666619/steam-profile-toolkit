// Pages Function：代理 Steam 成就清单接口，Steam Web API Key 仅在服务端注入（环境变量 STEAM_API_KEY），不下发浏览器。
// 路由：GET /api/achievements?appid=<AppID>

function json(obj, status){
  const ok = (status || 200) === 200;
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": ok ? "public, max-age=600" : "no-store, no-cache"
    }
  });
}

function fixIcon(icon){
  if(!icon) return "";
  // Steam 新老游戏图标都落在 community_assets/images/apps/<appid>/<file>；
  // schema 给的旧目录 steamcommunity/public/images/apps/ 对新游戏已 404，这里按 apps/<id>/<file> 归一到可达图床。
  var m = /\/apps\/(\d+)\/([^/?#]+)/.exec(icon);
  if(m){
    return "https://shared.fastly.steamstatic.com/community_assets/images/apps/" + m[1] + "/" + m[2];
  }
  if(/^https?:\/\//.test(icon)) return icon;
  return "https://shared.fastly.steamstatic.com/steamcommunity/public/images/achievements/" +
    String(icon).replace(/^\//, "");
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
  const { request, env } = context;
  const KEY = env.STEAM_API_KEY;
  if(!KEY) return json({ error: "代理未配置 Steam API Key", notConfigured: true }, 501);

  const url = new URL(request.url);
  const appid = (url.searchParams.get("appid") || "").trim();
  if(!/^\d+$/.test(appid)) return json({ error: "缺少有效的 AppID" }, 400);

  const target = "https://api.steampowered.com/ISteamUserStats/GetSchemaForGame/v2/?key=" +
    encodeURIComponent(KEY) + "&appid=" + encodeURIComponent(appid) + "&l=schinese";

  try{
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 10000);
    const r = await fetch(target, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
      },
      signal: ctrl.signal,
      cf: { cacheTtl: 600, cacheEverything: true }
    });
    clearTimeout(timer);
    if(!r.ok) return json({ error: "Steam 成就接口失败 (" + r.status + ")" }, 502);
    const data = await r.json();
    const game = data.game || {};
    const raw = (game.availableGameStats && game.availableGameStats.achievements) || [];
    const achievements = raw.map(function(a){
      return {
        name: a.displayName || a.name || "成就",
        description: a.description || "",
        icon: fixIcon(a.icon),
        hidden: !!a.hidden
      };
    }).filter(function(a){ return !!a.icon; });
    return json({ name: game.gameName || "游戏", achievements });
  }catch(e){
    return json({ error: "成就服务暂不可用" }, 502);
  }
}
