// Edge Function：作者发布新作品后，给开启邮件通知的关注者发通知邮件。
// 链路：前端带 access_token 调用 -> RPC get_follower_contacts 校验权限并返回可收信联系人
//       -> 函数内 service role 取作品信息 -> 手写 SMTP over SSL 逐封发送 -> 写 email_outbox 去重。
// 不引入第三方依赖：数据库走 Supabase REST，SMTP 走 Deno.connectTls。

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") || "";
// 优先读取自建 secret（legacy 三段式 JWT）；回退平台自动注入项。
// 新格式 sb_secret_/sb_publishable_ 一段式 key 会被 PostgREST 按 JWT 解析报 PGRST301。
const ANON_KEY = Deno.env.get("ANON_JWT") || Deno.env.get("SUPABASE_ANON_KEY") || "";
const SERVICE_KEY = Deno.env.get("SERVICE_JWT") || Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";
const SMTP_HOST = Deno.env.get("SMTP_HOST") || "smtp.qq.com";
const SMTP_PORT = Number(Deno.env.get("SMTP_PORT") || "465");
const SMTP_USER = Deno.env.get("SMTP_USER") || "";
const SMTP_PASS = Deno.env.get("SMTP_PASS") || "";
const FROM_NAME = Deno.env.get("SMTP_FROM_NAME") || "SteamCanvas";
const SITE_URL = (Deno.env.get("SITE_URL") || "https://steamcanvas.kz.ci/").replace(/\/$/, "");

// 邮件渠道：resend（海外 HTTP API，投递率高）或 smtp（手写 SSL 兜底）。
// 未显式指定时：配了 RESEND_API_KEY 走 resend，否则回退 smtp。
const RESEND_API_KEY = Deno.env.get("RESEND_API_KEY") || "";
const MAIL_FROM = Deno.env.get("MAIL_FROM") || (FROM_NAME + " <" + (SMTP_USER || "noreply@steamcanvas.kz.ci") + ">");
const MAIL_PROVIDER = (Deno.env.get("MAIL_PROVIDER") || (RESEND_API_KEY ? "resend" : "smtp")).toLowerCase();

// ---- 待发队列重试策略：指数退避，30s 起步、翻倍，封顶 30 分钟；最多 5 次 ----
const MAX_ATTEMPTS = 5;
const BACKOFF_BASE_SEC = 30;
const BACKOFF_CAP_SEC = 1800;
function backoffSec(attempts: number): number {
  const exp = Math.pow(2, Math.max(0, attempts - 1));
  return Math.min(BACKOFF_BASE_SEC * exp, BACKOFF_CAP_SEC);
}
function nowIso(): string { return new Date().toISOString(); }

const json = (obj: unknown, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" },
  });

function b64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}

function escapeHtml(s: string): string {
  return String(s || "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

async function rest(path: string, opts: { token?: string; service?: boolean; method?: string; body?: unknown; headers?: Record<string,string> } = {}) {
  const headers: Record<string, string> = {
    apikey: ANON_KEY,
    "Content-Type": "application/json",
    ...(opts.headers || {}),
  };
  if (opts.service) headers.Authorization = "Bearer " + SERVICE_KEY;
  else if (opts.token) headers.Authorization = "Bearer " + opts.token;
  const r = await fetch(SUPABASE_URL + "/rest/v1/" + path, {
    method: opts.method || "GET",
    headers,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((data && data.message) || ("REST " + r.status));
  return data;
}

// ---- Resend HTTP API（海外渠道，东京节点直连，规避跨境 SMTP 风控）----
async function sendViaResend(to: string, subject: string, html: string) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: "Bearer " + RESEND_API_KEY,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ from: MAIL_FROM, to: [to], subject, html }),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error("Resend " + r.status + " " + (data.message || JSON.stringify(data)));
  return data;
}

// ---- 极简 SMTP over SSL（465）----
class Smtp {
  private conn: Deno.TlsConn | null = null;
  private enc = new TextEncoder();
  private dec = new TextDecoder();

  async connect() {
    this.conn = await Deno.connectTls({ hostname: SMTP_HOST, port: SMTP_PORT });
    await this.readReply(); // 220 banner
    await this.sendCmd("EHLO steamcanvas.local", [250]);
    await this.sendCmd("AUTH LOGIN", [334]);
    await this.sendCmd(b64(SMTP_USER), [334]);
    await this.sendCmd(b64(SMTP_PASS), [235]);
  }

  private async readReply(): Promise<string> {
    if (!this.conn) throw new Error("SMTP 未连接");
    const buf = new Uint8Array(8192);
    let raw = "";
    for (;;) {
      const n = await this.conn.read(buf);
      if (n === null) break;
      raw += this.dec.decode(buf.subarray(0, n));
      const lines = raw.split("\r\n");
      if (lines.length >= 2 && /^\d{3} /.test(lines[lines.length - 2])) break;
      if (/^\d{3}$/.test(raw.trim())) break;
    }
    return raw.trim();
  }

  private async sendCmd(cmd: string, expect: number[]): Promise<string> {
    if (!this.conn) throw new Error("SMTP 未连接");
    await this.conn.write(this.enc.encode(cmd + "\r\n"));
    const resp = await this.readReply();
    const code = Number(resp.slice(0, 3));
    if (!expect.includes(code)) throw new Error("SMTP " + cmd + " -> " + resp);
    return resp;
  }

  async sendMail(to: string, subject: string, html: string) {
    await this.sendCmd("MAIL FROM:<" + SMTP_USER + ">", [250]);
    await this.sendCmd("RCPT TO:<" + to + ">", [250, 251]);
    await this.sendCmd("DATA", [354]);
    const msgId = "<" + crypto.randomUUID() + "@" + SITE_URL.replace(/^https?:\/\//, "").replace(/\/$/, "") + ">";
    const headers = [
      "From: =?UTF-8?B?" + b64(FROM_NAME) + "?= <" + SMTP_USER + ">",
      "To: " + to,
      "Subject: =?UTF-8?B?" + b64(subject) + "?=",
      "Date: " + new Date().toUTCString(),
      "Message-ID: " + msgId,
      "MIME-Version: 1.0",
      "Content-Type: text/html; charset=UTF-8",
      "Content-Transfer-Encoding: base64",
      "X-Mailer: SteamCanvas",
      "",
      b64(html),
      ".",
    ].join("\r\n");
    if (!this.conn) throw new Error("SMTP 未连接");
    await this.conn.write(this.enc.encode(headers + "\r\n"));
    const fin = await this.readReply();
    const code = Number(fin.slice(0, 3));
    if (![250, 251].includes(code)) throw new Error("SMTP DATA -> " + fin);
  }

  async close() {
    try { await this.sendCmd("QUIT", [221, 250]); } catch { /* 忽略 */ }
    this.conn?.close();
  }
}

function renderHtml(opts: { author: string; title: string; summary: string; cover: string; link: string }): string {
  const name = escapeHtml(opts.author || "一位作者");
  const title = escapeHtml(opts.title);
  const summary = escapeHtml((opts.summary || "").slice(0, 120));
  const cover = opts.cover && /^https?:\/\//.test(opts.cover)
    ? `<div style="margin:0 0 18px;"><img src="${escapeHtml(opts.cover)}" alt="${title}" style="width:100%;max-width:520px;border-radius:12px;display:block;"></div>`
    : "";
  return `<!doctype html><html><body style="margin:0;padding:0;background:#0f1419;font-family:-apple-system,Segoe UI,Microsoft YaHei,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:28px 20px;">
    <div style="background:#1a212b;border:1px solid #2a333f;border-radius:18px;padding:26px;">
      <div style="color:#8b98a8;font-size:13px;letter-spacing:1px;">SteamCanvas · 新作品提醒</div>
      <div style="margin:16px 0 4px;color:#e8eef5;font-size:18px;">${name} 发布了新作品</div>
      <div style="margin:6px 0 18px;color:#e8eef5;font-size:22px;font-weight:700;">${title}</div>
      ${cover}
      ${summary ? `<p style="color:#aab6c4;font-size:14px;line-height:1.7;margin:0 0 18px;">${summary}</p>` : ""}
      <a href="${escapeHtml(opts.link)}" style="display:inline-block;background:#2f6fed;color:#fff;text-decoration:none;padding:11px 22px;border-radius:10px;font-size:15px;">查看作品</a>
    </div>
    <div style="margin-top:18px;color:#6b7787;font-size:12px;line-height:1.7;">
      你在 SteamCanvas 关注了 ${name}。若不想再收到作者更新邮件，可在站点「设置」中关闭邮件通知。
    </div>
  </div></body></html>`;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") {
    return new Response(null, {
      headers: {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization",
      },
    });
  }
  if (req.method !== "POST") return json({ error: "仅支持 POST" }, 405);

  const auth = req.headers.get("Authorization") || "";
  const token = auth.replace(/^Bearer\s+/i, "");
  if (!token) return json({ error: "缺少登录凭证" }, 401);

  let postId: string;
  try {
    const body = await req.json();
    postId = String(body.post_id || "");
  } catch { return json({ error: "请求体不是合法 JSON" }, 400); }
  if (!postId) return json({ error: "缺少 post_id" }, 400);

  try {
    // 1) 校验权限并取可收信联系人（RPC 内部鉴权 + 过滤 notify_email / 未封禁 / 未发过信）
    const contacts = await rest("rpc/get_follower_contacts", {
      token, method: "POST", body: { p_post_id: postId },
    });
    const list: Array<{ id: string; email: string; username: string; nickname: string }> = Array.isArray(contacts) ? contacts : [];
    if (list.length === 0) return json({ sent: 0, contacts: 0, note: "暂无可通知的关注者" });

    // 2) service role 取作品与作者信息
    const posts = await rest("posts?id=eq." + encodeURIComponent(postId) + "&select=title,cover,body,author_id", { service: true });
    const post = (posts || [])[0];
    if (!post) return json({ error: "作品不存在" }, 404);
    const authors = await rest("profiles?id=eq." + encodeURIComponent(post.author_id) + "&select=username,nickname", { service: true });
    const author = (authors || [])[0] || {};
    const authorName = author.nickname || author.username || "一位作者";

    const link = SITE_URL + "#post=" + encodeURIComponent(postId);
    const subject = authorName + " 发布了新作品《" + post.title + "》";
    const html = renderHtml({ author: authorName, title: post.title, summary: post.body || "", cover: post.cover || "", link });

    // 3) 先把联系人批量入队（pending，冲突忽略不覆盖已有状态），再逐封发送并回写队列结果。
    //    发送成功 -> sent(终态)；失败 -> attempts+1，达上限 failed(终态)，否则 pending 按退避重试。
    await rest("email_outbox?on_conflict=post_id,recipient_id,channel", {
      service: true, method: "POST",
      headers: { Prefer: "resolution=ignore-duplicates" },
      body: list.map((c) => ({ post_id: postId, recipient_id: c.id, recipient_email: c.email, channel: "post_new", status: "pending" })),
    });

    let smtp: Smtp | null = null;
    if (MAIL_PROVIDER === "smtp") {
      smtp = new Smtp();
      await smtp.connect();
    }
    let sent = 0, failed = 0, retrying = 0;
    const failedDetail: string[] = [];
    for (const c of list) {
      const q = "email_outbox?post_id=eq." + encodeURIComponent(postId) +
        "&recipient_id=eq." + encodeURIComponent(c.id) + "&channel=eq.post_new";
      try {
        if (MAIL_PROVIDER === "resend") {
          await sendViaResend(c.email, subject, html);
        } else {
          await smtp!.sendMail(c.email, subject, html);
        }
        await rest(q, { service: true, method: "PATCH", body: {
          status: "sent", sent_at: nowIso(), last_error: null, updated_at: nowIso(),
        }});
        sent++;
      } catch (e) {
        const cur = await rest(q + "&select=attempts,max_attempts", { service: true }).catch(() => []);
        const row = (Array.isArray(cur) ? cur : [])[0] || { attempts: 0, max_attempts: MAX_ATTEMPTS };
        const attempts = (row.attempts || 0) + 1;
        const max = row.max_attempts || MAX_ATTEMPTS;
        const dead = attempts >= max;
        await rest(q, { service: true, method: "PATCH", body: {
          attempts,
          last_error: String(e).slice(0, 300),
          status: dead ? "failed" : "pending",
          next_attempt_at: dead ? null : new Date(Date.now() + backoffSec(attempts) * 1000).toISOString(),
          updated_at: nowIso(),
        }}).catch(() => { /* 回写失败留给下一轮中继补记 */ });
        if (dead) failed++; else retrying++;
        failedDetail.push(c.email + ":" + String(e));
      }
    }
    if (smtp) await smtp.close();
    return json({ queued: list.length, sent, failed, retrying, contacts: list.length, failed_detail: failedDetail, provider: MAIL_PROVIDER });
  } catch (e) {
    return json({ error: String(e) }, 502);
  }
});
