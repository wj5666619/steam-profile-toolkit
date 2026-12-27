// Pages Function：内容审核代理（方舟豆包大模型）。
// 路由：POST /api/moderate
// 入参：{ title, body, tags, nickname, kind } —— 任一文本字段参与判定。
// 说明：审核 Key / 模型 ID 仅在服务端环境变量注入，不下发浏览器。
//   env.ARK_API_KEY   方舟 API Key
//   env.ARK_MODEL     接入点 ID 或模型名
// 未配置时返回 501（前端降级为仅本地敏感词预审，不阻断发布）；
// 上游抖动时 fail-open 放行并标记 degraded，避免审核服务故障导致全站无法发布。

const ARK_ENDPOINT = "https://ark.cn-beijing.volces.com/api/v3/chat/completions";
const FETCH_TIMEOUT = 8000;
const MAX_TEXT = 4000;

const SYSTEM_PROMPT = [
  "你是一个中文社区内容安全审核员。判断待审文本是否包含以下任一类违规内容：",
  "色情低俗、赌博、毒品、暴力血腥、政治敏感、辱骂或歧视、违法犯罪、垃圾广告引流、诈骗。",
  "只根据文本内容判断，不要推测作者身份；正常的游戏、壁纸、主页美化分享一律视为合规。",
  '严格输出 JSON，不要输出多余文字或代码块：',
  '合规输出 {"pass":true}；违规输出 {"pass":false,"label":"违规类别","reason":"一句话说明"}。'
].join("\n");

function json(obj, status){
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": "*",
      "Cache-Control": "no-store"
    }
  });
}

function buildText(input){
  const parts = [];
  if(input.kind) parts.push("类型：" + String(input.kind));
  if(input.nickname) parts.push("昵称：" + String(input.nickname));
  if(input.title) parts.push("标题：" + String(input.title));
  if(input.body) parts.push("正文：" + String(input.body));
  if(Array.isArray(input.tags) && input.tags.length) parts.push("标签：" + input.tags.join("、"));
  let text = parts.join("\n").trim();
  if(text.length > MAX_TEXT) text = text.slice(0, MAX_TEXT);
  return text;
}

function parseVerdict(content){
  if(!content) return { pass: true };
  let raw = String(content).trim();
  // 剥离可能包裹的 ```json ... ``` 代码块
  const fence = /^```(?:json)?\s*([\s\S]*?)\s*```$/i.exec(raw);
  if(fence) raw = fence[1].trim();
  const start = raw.indexOf("{"), end = raw.lastIndexOf("}");
  if(start >= 0 && end > start) raw = raw.slice(start, end + 1);
  let parsed;
  try { parsed = JSON.parse(raw); } catch(_) { return { pass: true }; }
  const pass = parsed.pass !== false;
  return {
    pass: pass,
    label: pass ? "" : (String(parsed.label || "违规内容")),
    reason: pass ? "" : (String(parsed.reason || "内容不符合社区规范"))
  };
}

export async function onRequestOptions(){
  return new Response(null, {
    headers: {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type"
    }
  });
}

export async function onRequestPost(context){
  const { request, env } = context;
  const KEY = env.ARK_API_KEY;
  const MODEL = env.ARK_MODEL;

  if(!KEY || !MODEL){
    return json({ notConfigured: true, pass: true, degraded: true }, 501);
  }

  let input = {};
  try { input = await request.json(); } catch(_) { return json({ error: "请求格式不正确" }, 400); }
  const text = buildText(input);
  if(!text) return json({ pass: true });

  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT);
  let r;
  try{
    r = await fetch(ARK_ENDPOINT, {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        model: MODEL,
        temperature: 0,
        response_format: { type: "json_object" },
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
          { role: "user", content: "待审文本：\n" + text }
        ]
      }),
      signal: ctrl.signal
    });
  }catch(e){
    clearTimeout(timer);
    return json({ pass: true, degraded: true, reason: "审核服务暂不可用" }, 200);
  }
  clearTimeout(timer);

  if(!r.ok){
    return json({ pass: true, degraded: true, reason: "审核服务暂不可用" }, 200);
  }

  let data;
  try { data = await r.json(); } catch(_) { return json({ pass: true, degraded: true }, 200); }
  const content = data && data.choices && data.choices[0] && data.choices[0].message
    ? data.choices[0].message.content : "";
  return json(parseVerdict(content));
}
