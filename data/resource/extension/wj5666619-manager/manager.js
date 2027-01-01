(() => {
  'use strict';
  const origin = 'https://steamcommunity.com';
  const owner = String(window.g_steamID);
  if (location.origin !== origin || window !== top) return;
  if (!/^\d{17}$/.test(owner) || window.g_rgProfileData?.steamid !== owner) {
    alert('请先登录并打开自己的 Steam 社区主页。');
    return;
  }
  if (document.getElementById('neko-workshop')) return;
  const host = document.createElement('div');
  host.id = 'neko-workshop';
  document.body.append(host);
  const root = host.attachShadow({mode:'open'});
  root.innerHTML = '<style>' +
    '*{box-sizing:border-box}dialog{color:#eff6ff;background:#101a27;border:1px solid #324860;border-radius:18px;padding:0;width:min(1160px,96vw);height:92vh;font:15px/1.5 system-ui,"Microsoft Yahei",sans-serif;text-align:left;color-scheme:dark}' +
    'dialog[open]{display:flex;flex-direction:column}dialog::backdrop{background:#030911dd}header,footer,nav{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:16px 22px;background:#162536}nav{padding:8px 22px;background:#101a27}h1{margin:0;font-size:21px}span{flex:1}small,a{color:#93cdef}a{text-decoration:none}a:hover{text-decoration:underline}' +
    'button{font:inherit;font-size:14px;background:#27435c;border:none;color:white;padding:9px 15px;border-radius:8px;cursor:pointer}button:hover{filter:brightness(1.2)}button:disabled{opacity:.45;cursor:default}#remove{background:#ae344a}#end{background:#915029}button[hidden]{display:none}.place{background:#1f7a63;color:#eafff7;margin:6px 0 0}' +
    'main{overflow:auto;flex:1;padding:12px 22px 24px;display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(175px,1fr));align-content:start}article{border:2px solid transparent;background:#192a3c;border-radius:12px;padding:9px;min-width:0}article:has(:checked){border-color:#59d9bf;background:#163841}img{width:100%;height:210px;background:#09121d;object-fit:contain;display:block;border-radius:7px;margin-bottom:8px}label{cursor:pointer;display:block}input{accent-color:#59d9bf;width:17px;height:17px;vertical-align:middle}b{display:block;color:#80e4d0;font-size:13px;margin:6px 0;overflow-wrap:anywhere}#status{color:#bed0e0;padding:6px 22px;overflow-wrap:anywhere}footer{border-top:1px solid #304256}#result{max-height:85px;overflow:auto;white-space:pre-line;padding:0 22px;color:#ffda9e}</style>' +
    '<style>#tabs{display:flex;flex-wrap:wrap;gap:4px;background:#0c1724;padding:4px;border-radius:11px}#tabs button{background:none;color:#b1c7dc}#tabs [aria-pressed=true]{background:#275678;color:#ecfaff;box-shadow:inset 0 -2px #73d6ff}#tabs button:disabled{opacity:.85}article h3{font:inherit;font-weight:600;margin:5px 0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#hint{color:#bad1e4;font-size:14px}@media(max-width:800px){#tabs{order:5;width:100%}#tabs button{flex:1;padding:8px 4px}}</style>' +
    '<style>header img{width:48px;height:48px;margin:0;border-radius:12px}header img:not([src]){display:none}header span{min-width:205px}header h1{letter-spacing:.2px}</style>' +
    '<dialog><header><img id="neko-logo" alt=""><span><h1>SteamCanvas 作品管理</h1><small></small></span>' +
    '<div id="tabs" role="group" aria-label="作品类型"><button data-type="art">艺术作品</button><button data-type="guide">指南作品</button><button data-type="workshop">创意工坊作品</button></div>' +
    '<button id="refresh">刷新</button><button id="close">关闭</button></header>' +
    '<nav><button id="all">选中可删除作品</button><button id="none">取消全选</button><span></span><div id="hint"></div></nav>' +
    '<div id="status" role="status"></div><main></main><div id="result"></div>' +
    '<footer><span id="count"></span><button id="end" hidden>停止后续删除</button><button id="remove">删除所选</button></footer></dialog>';
  const el = selector => root.querySelector(selector);
  const dialog = el('dialog');
  const status = message => { el('#status').textContent = message; };
  el('small').textContent = 'Steam ID ' + owner;
  if (typeof arguments !== 'undefined' && arguments[0]?.startsWith?.('data:image/png;base64,')) {
    el('#neko-logo').src = arguments[0];
  }
  dialog.showModal();
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  const check = (ok, reason) => { if (!ok) throw new Error(reason); };
  const parser = new DOMParser();
  const base = '/profiles/' + owner + '/';
  const items = new Map();
  // 工具产出物（AppID 480 工坊 GIF）挂载到「我的创意工坊展柜」(customization_type 12)。
  const SHOWCASE_TYPE = 12;
  const SHOWCASE_SLOTS = 15;
  function parseSlot(text) {
    try { const d = JSON.parse(text); return d && typeof d === 'object' ? d : {}; }
    catch (e) { return {}; }
  }
  const tabs = [...root.querySelectorAll('#tabs button')];
  const paths = {
    art:'images/?view=grid&browsefilter=myfiles&',
    guide:'myworkshopfiles/?section=guides&browsefilter=myfiles&',
    workshop:'publishedfilebrowsepopup/myworkshopitemsforshowcase/?'
  };
  let type = 'workshop';
  const category = () => tabs.find(tab => tab.dataset.type === type).textContent;
  let busy = false, stopped = false, stale = true;

  async function request(path, options = {}) {
    const response = await fetch(origin + path, {
      credentials:'same-origin', mode:'same-origin', cache:'no-store',
      signal:AbortSignal.timeout(20000), ...options
    });
    check(response.status !== 429, 'Steam 限流，请稍后再刷新。');
    check(response.ok, 'Steam 返回 HTTP ' + response.status);
    check(!response.url.includes('/login'), '登录已失效，请重新登录。');
    return response;
  }

  async function profile() {
    const html = await (await request(base)).text();
    const doc = parser.parseFromString(html, 'text/html');
    // Steam's Prototype replaces Array.from with $A, ignoring the mapper.
    const scripts = [...doc.scripts].map(s => s.textContent).join('\n');
    check(scripts.match(/\bg_steamID\s*=\s*["'](\d+)["']/)?.[1] === owner &&
      scripts.match(/\bg_rgProfileData\s*=\s*\{[^\n]*?"steamid"\s*:\s*"(\d+)"/)?.[1] === owner,
      '无法确认当前账号与主页归属，请重新打开自己的 Steam 主页。');
    const locked = new Set();
    for (const link of doc.querySelectorAll('a[data-publishedfileid],a[href*="filedetails/"]')) {
      const id = link.dataset.publishedfileid || link.href.match(/[?&]id=(\d+)/)?.[1];
      if (id) locked.add(id);
    }
    check(!doc.querySelector('.myworkshop_showcase') ||
      doc.querySelector('.myworkshop_showcase a[data-publishedfileid]'), '展柜结构无法识别，已停止。');
    return locked;
  }

  function listing(doc) {
    if (type === 'workshop') return doc.querySelectorAll('a.ugc[data-publishedfileid]');
    const section = type === 'art' ? 'images' : 'guides';
    check(doc.querySelector('.sectionTab.active.' + section) && doc.querySelector('#byuser[checked]') &&
      !doc.querySelector('#favoritedbyuser[checked]'), '无法确认是本人发布的' + category() + '，已停止。');
    return doc.querySelectorAll(type === 'art'
      ? '#BatchScreenshotManagement a.profile_media_item[data-publishedfileid]'
      : '.workshopItemCollectionContainer a.workshopItemCollection[data-publishedfileid]');
  }

  function readItem(node, id) {
    const art = type === 'art';
    const tile = node.querySelector('.imgWallItem');
    const src = art ? tile?.style.backgroundImage.match(/url\(["']?([^"')]+)/)?.[1]
      : node.querySelector('img.workshopItemPreviewImage')?.getAttribute('src');
    const image = /^https:\/\/images\.steamusercontent\.com\/ugc\/\d+\/[a-f0-9]+\/(?:\?|$)/i.test(src || '')
      ? src.split('?')[0] : '';
    const box = node.closest('.workshopItem') || node;
    const title = (node.querySelector('.workshopItemTitle')
      || box.querySelector('.workshopItemTitle')
      || node.closest('.workshopItemCollectionContainer')?.querySelector('.workshopItemTitle'))
      ?.textContent.trim() || '';
    const item = {id, image, title, type, app:node.dataset.appid};
    if (art) {
      const form = node.closest('form');
      const action = form?.querySelector('#BatchScreenshotManagementAction')?.name;
      const checkbox = tile?.querySelector('input[type=checkbox]');
      if (action && /^[a-zA-Z_]+$/.test(action) && checkbox?.name === 'screenshots[' + id + ']') {
        item.action = action;
        item.value = checkbox.value;
      }
    }
    return item;
  }

  async function inventory(onProgress) {
    const found = new Map();
    let total, pages = 1;
    for (let p = 1; p <= pages; p++) {
      if (p > 1) await pause(150);
      const path = base + paths[type] + 'p=' + p + '&l=english';
      const doc = parser.parseFromString(await (await request(path)).text(), 'text/html');
      const nodes = listing(doc);
      const paging = type === 'art' ? doc.querySelector('.pagingPageLinks')?.parentElement
        : doc.querySelector('.workshopBrowsePagingInfo');
      const numbers = paging?.textContent.replace(/,/g,'').match(/\d+/g);
      if (numbers?.length >= 3 && numbers[2] !== '0') {
        const [first,last,size] = numbers.map(Number);
        if (p === 1) {
          total = size;
          pages = Math.ceil(size / Math.max(1,nodes.length));
        }
        check(size === total && first === found.size + 1 && last === found.size + nodes.length &&
          nodes.length && pages <= 500, '分页发生变化，请刷新。');
      } else {
        check(p === 1 && !doc.querySelector('.pagelink,.pagingPageLinks a') &&
          (nodes.length || doc.querySelector('.workshopBrowseNoItems,.workshopBrowseNoResults') ||
          /no (?:matching |published )?(?:files|items|entries|artwork|guides)|\b0 entries|of 0\b/i.test(paging?.textContent || doc.body.innerText)),
          '未读到有效的' + category() + '列表，不能确认是空列表。');
        total = nodes.length;
      }
      for (const node of nodes) {
        const id = node.dataset.publishedfileid;
        check(/^\d+$/.test(id) && !found.has(id), '作品 ID 无效或分页重复，请刷新。');
        found.set(id, readItem(node, id));
      }
      onProgress?.(p, pages, found.size, total);
    }
    check(found.size === total, '作品列表不完整。');
    return found;
  }

  // 读取编辑页「我的创意工坊展柜」当前槽位占用：{slot: publishedfileid|null}
  async function showcaseSlots() {
    const doc = parser.parseFromString(await (await request(base + 'edit/showcases')).text(), 'text/html');
    const root = doc.querySelector('#showcase_preview_' + SHOWCASE_TYPE);
    const slots = {};
    if (root) {
      [...root.querySelectorAll('[data-slotjson]')].forEach(el => {
        const d = parseSlot(el.getAttribute('data-slotjson'));
        if (d.slot != null) slots[d.slot] = d.publishedfileid || null;
      });
    }
    return slots;
  }

  async function placeOnShowcase(item, slot) {
    check(window.g_steamID === owner && window.g_sessionID, '登录已失效，请重新打开自己的主页。');
    const profileUrl = window.g_rgProfileData?.url || base;
    const relPath = profileUrl.startsWith('/') ? profileUrl : new URL(profileUrl).pathname;
    const endpoint = relPath.replace(/\/?$/, '/') + 'ajaxsetshowcaseconfig';
    const params = new URLSearchParams({
      customization_type: String(SHOWCASE_TYPE),
      purchaseid: '0',
      slot: String(slot),
      sessionid: window.g_sessionID,
      appid: String(item.app),
      publishedfileid: item.id,
    });
    const res = await request(endpoint, {method:'POST', body:params});
    const body = await res.text();
    let payload = {};
    try { payload = JSON.parse(body); } catch (e) {}
    check(Number(payload.result) === 1, 'Steam 未确认上展柜：' + body.slice(0, 120));
  }

  async function onPlace(item) {
    if (busy || stale) return;
    busy = true;
    update();
    try {
      const slots = await showcaseSlots();
      let slot = Object.keys(slots).map(Number).find(s => !slots[s]);
      if (slot == null) {
        const ans = prompt('工坊展柜已满（' + SHOWCASE_SLOTS + ' 槽）。\n输入要覆盖的槽位编号 0-' + (SHOWCASE_SLOTS - 1) + '：');
        slot = Number(ans);
        check(Number.isInteger(slot) && slot >= 0 && slot < SHOWCASE_SLOTS, '槽位编号无效。');
      } else {
        const ans = prompt('挂到工坊展柜第 ' + (slot + 1) + ' 槽（编号 ' + slot + '）？\n输入「' + slot + '」确认：');
        if (ans !== String(slot)) { busy = false; update(); return; }
      }
      await placeOnShowcase(item, slot);
      item.lock = '主页展示中';
      item.note.textContent = '已上展柜';
      item.box.checked = false;
      status('作品 ' + item.id + ' 已挂到工坊展柜槽位 ' + slot + '。');
    } catch (e) {
      status(e.message);
    } finally {
      busy = false;
      update();
    }
  }

  const selected = () => [...items.values()].filter(x => x.box.checked && !x.lock);
  function update() {
    for (const tab of tabs) {
      tab.disabled = busy;
      tab.setAttribute('aria-pressed', String(tab.dataset.type === type));
    }
    el('#hint').textContent = (type === 'workshop' ? '仅 AppID 480 · ' : '') + '展示中的作品已锁定';
    const count = selected().length;
    el('#count').textContent = '已选 ' + count + ' / ' + items.size + ' 件';
    el('#remove').disabled = busy || stale || !count;
    el('#refresh').disabled = el('#close').disabled = busy;
    el('#all').disabled = el('#none').disabled = busy || stale;
    for (const item of items.values()) {
      item.box.disabled = busy || stale || !!item.lock || !item.loaded;
      const placeable = type === 'workshop' && String(item.app) === '480' && !!item.image && !item.lock;
      item.placeBtn.hidden = busy || stale || !placeable;
      item.placeBtn.disabled = busy || stale;
    }
  }
  function render(data, locked) {
    items.clear();
    el('main').replaceChildren();
    for (const item of data.values()) {
      const card = document.createElement('article');
      card.innerHTML = '<label><img alt="无法载入预览"><input type="checkbox"> <strong></strong></label><b></b><button class="place" hidden>上展柜</button><a target="_blank" rel="noopener noreferrer">查看详情 ↗</a>';
      const {id,image,app} = item;
      item.box = card.querySelector('input');
      item.note = card.querySelector('b');
      item.placeBtn = card.querySelector('.place');
      if (item.title) {
        const title = document.createElement('h3');
        title.textContent = item.title;
        title.title = item.title;
        item.note.before(title);
      }
      item.lock = locked.has(id) ? '主页展示中' : !/^\d+$/.test(app) ? '应用未知' :
        type === 'workshop' && app !== '480' ? '其他应用' : !image ? '无预览' : '';
      item.note.textContent = item.lock || '可选择';
      card.querySelector('strong').textContent = id;
      card.querySelector('a').href = origin + '/sharedfiles/filedetails/?id=' + id;
      const img = card.querySelector('img');
      if (image) {
        img.onload = () => { item.loaded = true; update(); };
        img.onerror = () => {
          item.lock = item.lock || '预览加载失败';
          item.note.textContent = item.lock;
          item.box.checked = false;
          update();
        };
        img.src = image;
      }
      item.placeBtn.onclick = () => onPlace(item);
      items.set(id, item);
      el('main').append(card);
    }
  }

  async function refresh() {
    if (busy) return;
    busy = stale = true;
    update();
    status('正在核对登录账号并读取' + category() + '…');
    try {
      const locked = await profile();
      const data = await inventory((p, n, got) =>
        status('正在读取' + category() + '（第 ' + p + '/' + n + ' 页，已 ' + got + ' 件）…'));
      render(data, locked);
      stale = false;
      status(data.size ? '点击图片勾选，点击详情查看作品。删除会永久移除 Steam 作品。' : '没有' + category() + '。');
    } catch (e) { status(e.message); }
    finally { busy = false; update(); }
  }

  async function removeSelected() {
    const queue = selected();
    if (!queue.length || busy || stale) return;
    const answer = prompt('永久删除 Steam ' + category() + '，无法撤销。\n账号 ' + owner +
      '\n作品 ID：' + queue.map(x => x.id).join('、') +
      '\n输入「删除 ' + queue.length + '」确认。');
    if (answer !== '删除 ' + queue.length) return;
    busy = stale = true;
    stopped = false;
    el('#end').hidden = false;
    el('#result').textContent = '';
    update();
    let done = 0, pending;
    try {
      let data = await inventory();
      for (const item of queue) {
        const {id,image} = item;
        status('核对中 · ' + id + ' · 已删除 ' + done + ' / ' + queue.length);
        if (stopped) break;
        const locked = await profile();
        if (stopped) break;
        const fresh = data.get(id);
        check(!item.lock && !locked.has(id) && image && fresh?.image === image &&
          fresh.type === type && item.type === type && fresh.app === item.app &&
          fresh.title === item.title && (type !== 'workshop' || fresh.app === '480'),
          id + ' 已变更或正在展示，请刷新。');
        check(window.g_steamID === owner && window.g_sessionID, '登录已失效。');
        pending = item;
        item.note.textContent = '提交中…';
        // Use Steam's artwork form when available, submitting exactly one verified ID.
        const nativeArt = type === 'art' && fresh.action;
        const params = new URLSearchParams({sessionid:window.g_sessionID});
        if (nativeArt) {
          params.set(fresh.action, 'delete');
          params.set('screenshots[' + id + ']', fresh.value);
        } else {
          params.set('id', id);
          params.set('appid', fresh.app);
        }
        const res = await request(nativeArt ? base + 'imagesaction' : '/sharedfiles/delete',
          {method:'POST', body:params});
        const body = await res.text();
        if (body.trim().startsWith('{')) {
          check(Number(JSON.parse(body).success) === 1, 'Steam 未确认删除。');
        }
        await pause(1400);
        const after = await inventory();
        check(!after.has(id) && after.size === data.size - 1 &&
          [...after.keys()].every(key => data.has(key)), '作品列表变化与预期不符。');
        data = after;
        item.box.checked = false;
        item.lock = item.note.textContent = '已移除';
        el('#result').textContent += id + '  已移除\n';
        pending = null;
        done++;
        update();
        if (!stopped && done < queue.length) await pause(1800);
      }
      status('已移除 ' + done + ' 件，未执行 ' + (queue.length - done) + ' 件。请刷新列表。');
    } catch (e) {
      if (pending) pending.note.textContent = '结果待核对';
      status('已停止，已核实移除 ' + done + ' 件。' + e.message +
        (pending ? ' 请刷新核对 ' + pending.id + '，勿直接重试。' : ''));
    } finally {
      busy = false;
      el('#end').hidden = true;
      update();
    }
  }
  root.addEventListener('change', update);
  for (const tab of tabs) tab.onclick = () => {
    if (busy || type === tab.dataset.type) return;
    type = tab.dataset.type;
    items.clear();
    el('main').replaceChildren();
    el('#result').textContent = '';
    refresh();
  };
  for (const name of ['all','none']) el('#' + name).onclick = () => {
    for (const item of items.values()) item.box.checked = !item.box.disabled && name === 'all';
    update();
  };
  el('#refresh').onclick = refresh;
  el('#remove').onclick = removeSelected;
  el('#end').onclick = () => { stopped = true; status('将停止后续删除，正在核对已提交的作品。'); };
  dialog.oncancel = e => { if (busy) e.preventDefault(); };
  dialog.onclose = () => host.remove();
  el('#close').onclick = () => dialog.close();
  refresh();
})();
