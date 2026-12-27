// Pages Function：代理 Steam 成就清单接口，Steam Web API Key 仅在服务端注入（环境变量 STEAM_API_KEY），不下发浏览器。
// 路由：GET /api/achievements?appid=<AppID>

function json(obj, status){
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": "public, max-age=600"
    }
  });
}

function fixIcon(icon){
  if(!icon) return "";
  if(/^https?:\/\//.test(icon)) return icon;
  return "https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/achievements/" +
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
    const r = await fetch(target, {
      headers: { "User-Agent": "SteamCanvas/1.0" },
      cf: { cacheTtl: 600, cacheEverything: true }
    });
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
