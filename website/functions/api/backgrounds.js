// Pages Function：代理第三方背景库，解析背景列表，规避浏览器跨域。
// 路由：GET /api/backgrounds?src=showcasemaker|steamprofile|all（默认 all 聚合）
// 说明：HTML 源做卡片提取；JSON 源直接读 items 结构化字段。上游 JS 动态渲染 / 挑战页抓不到时降级返回空列表。

const FETCH_TIMEOUT = 10_000;
const MAX_BODY = 1_500_000;
const MAX_ITEMS = 220;

const BROWSER_HEADERS = {
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
  "Accept": "text/html,application/json,*/*;q=0.8",
  "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
};

const PRIVATE_HOST = /^(localhost|.*\.local|127\.|0\.0\.0\.0|10\.|192\.168\.|169\.254\.|::1|fc|fd)/i;

// 已对接的第三方背景源；新增源在此登记并补对应解析器。
const SOURCES = {
  showcasemaker: {
    url: "https://showcasemaker.com/en/backgrounds/animated",
    kind: "html",
    parse: parseShowcaseMaker
  },
  steamprofile: {
    url: "https://steamprofile.io/api/v1/backgrounds?limit=40",
    kind: "json",
    parse: parseSteamprofile
  }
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

export async function onRequestOptions(){
  return new Response(null, {
    headers: {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type"
    }
  });
}

function decodeHtml(s){
  return String(s || "")
    .replace(/&quot;/g, '"').replace(/&#34;/g, '"')
    .replace(/&apos;/g, "'").replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
}

function textOf(block, re){
  const m = re.exec(block);
  return m ? m[1].trim() : "";
}

// showcasemaker：卡片 <figure class="bgp-card ..." data-bg="{json}">
function parseShowcaseMaker(html){
  const out = [];
  const cardRe = /<figure class="bgp-card[^"]*"([^>]*)>([\s\S]*?)<\/figure>/gi;
  let m;
  while((m = cardRe.exec(html))){
    const attrs = m[1], body = m[2];
    const db = /data-bg="([^"]+)"/i.exec(attrs);
    if(!db) continue;
    let j;
    try { j = JSON.parse(decodeHtml(db[1])); } catch(_){ continue; }
    if(!j.image) continue;
    const animated = !!(j.movie || j.mp4);
    const game = textOf(body, /bgp-card__game"[^>]*>([^<]+)/i);
    const metaRaw = textOf(body, /bgp-card__meta"[^>]*>([^<]+)/i);
    const ptMatch = metaRaw.match(/\d[\d\s]*\d|\d/);
    const points = ptMatch ? parseInt(ptMatch[0].replace(/\D/g, ""), 10) || 0 : 0;
    out.push({
      name: j.name || "背景",
      cover: j.image,
      video: j.movie || j.mp4 || "",
      game,
      points,
      pointsText: metaRaw.replace(/points?/i, "").trim(),
      animated,
      category: animated ? "animated" : "static",
      url: (j.appid && j.defid)
        ? "https://store.steampowered.com/points/shop/app/" + j.appid + "/reward/" + j.defid
        : "",
      source: "showcasemaker"
    });
  }
  return out.slice(0, MAX_ITEMS);
}

// steamprofile：公开 JSON API，items 含 name/game_name/url/type/video_url_*/points_shop_url
function parseSteamprofile(text){
  let j;
  try { j = JSON.parse(text); } catch(_){ return []; }
  const items = Array.isArray(j.items) ? j.items : [];
  return items.slice(0, 40).map(function(it){
    if(!it.url) return null;
    const animated = it.type === "animated";
    return {
      name: it.name || "背景",
      cover: it.url,
      video: it.video_url_webm || it.video_url_mp4 || "",
      game: it.game_name || "",
      points: 0,
      pointsText: "",
      animated,
      category: animated ? "animated" : "static",
      url: it.points_shop_url || "",
      source: "steamprofile"
    };
  }).filter(Boolean);
}

async function fetchText(target){
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT);
  try {
    const r = await fetch(target, {
      headers: BROWSER_HEADERS,
      redirect: "follow",
      signal: ctrl.signal,
      cf: { cacheTtl: 300 }
    });
    if(!r.ok) throw new Error("upstream " + r.status);
    let body = await r.text();
    return body.length > MAX_BODY ? body.slice(0, MAX_BODY) : body;
  } finally {
    clearTimeout(timer);
  }
}

async function loadSource(key){
  const source = SOURCES[key];
  if(!source) return [];
  const target = new URL(source.url);
  if(PRIVATE_HOST.test(target.hostname)) return [];
  const html = await fetchText(source.url);
  return source.parse(html);
}

export async function onRequestGet(context){
  const { request } = context;
  const url = new URL(request.url);
  const src = (url.searchParams.get("src") || "all").trim().toLowerCase();

  const keys = src === "all" ? Object.keys(SOURCES) : [src];
  const valid = keys.filter(k => SOURCES[k]);
  if(!valid.length) return json({ items: [], error: "未知背景源" }, 400);

  try {
    const settled = await Promise.allSettled(valid.map(loadSource));
    const seen = new Set();
    const items = [];
    for(const r of settled){
      if(r.status !== "fulfilled") continue;
      for(const it of r.value){
        const dedupe = it.cover || it.name;
        if(!dedupe || seen.has(dedupe)) continue;
        seen.add(dedupe);
        items.push(it);
      }
    }
    return json({ items: items.slice(0, MAX_ITEMS), source: src });
  } catch(e){
    const msg = (e && e.name === "AbortError") ? "背景库响应超时" : "背景库暂不可用";
    return json({ items: [], error: msg, degraded: true }, 200);
  }
}
