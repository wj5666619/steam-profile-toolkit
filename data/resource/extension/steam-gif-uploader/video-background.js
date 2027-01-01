// No cookies permission, API key, remote code, or SteamProfile server involved.
function spVideoCloudHost(host) {
  return !!spVideoCloudProvider(host);
}
const spVideoClaims = new Set();
const spVideoTransferTickets = new Map();
let spVideoDocumentLifecycle = Promise.resolve();
function spVideoDocumentTask(task) {
  const pending = spVideoDocumentLifecycle.then(task);
  spVideoDocumentLifecycle = pending.catch(()=>{});
  return pending;
}
async function spVideoOpenTransfer(key) {
  return spVideoDocumentTask(async()=>{
    if (!spVideoTransferTickets.has(key)) return;
    if (!chrome.offscreen?.createDocument) throw new Error('EXTENSION_UNAVAILABLE');
    const url = chrome.runtime.getURL('video-transfer.html');
    const contexts = chrome.runtime.getContexts ? await chrome.runtime.getContexts({contextTypes:['OFFSCREEN_DOCUMENT']}) : await clients.matchAll();
    if (contexts.some(c=>(c.documentUrl || c.url)?.split('#')[0] === url)) await chrome.offscreen.closeDocument();
    await chrome.offscreen.createDocument({url:'video-transfer.html#'+key,reasons:['BLOBS'],
      justification:'Prepare and upload the selected image Blob while a slow Steam Cloud response is pending.'});
  });
}
function spVideoCloseTransfer() {
  return spVideoDocumentTask(async()=>{
    if (!spVideoTransferTickets.size && chrome.offscreen?.closeDocument) {
      try {await chrome.offscreen.closeDocument();} catch {}
    }
  });
}

async function spVideoHandle(m, sender) {
  const source = new URL(sender.url || 'https://invalid/');
  if (sender.id !== chrome.runtime.id || !sender.tab || sender.frameId !== 0 ||
      source.origin !== 'https://steamcommunity.com' || source.pathname !== '/chat/' ||
      !source.searchParams.has('steamprofile_video')) throw new Error('Недопустимая страница');
  if (m.op === 'transferTicket') {
    for (const [key,ticket] of spVideoTransferTickets) if (ticket.expires < Date.now()) spVideoTransferTickets.delete(key);
    if (spVideoTransferTickets.size) throw Object.assign(new Error('Расширение ещё выполняет другую передачу.'),{code:'BRIDGE_BUSY'});
    const ticket = crypto.randomUUID();
    spVideoTransferTickets.set(ticket,{tab:sender.tab.id,expires:Date.now()+30000});
    return {ok:true,ticket};
  }
  if (!/^7656119\d{10}$/.test(m.account || '') || !/^[a-f0-9]{40}$/.test(m.sha || ''))
    throw new Error('Недопустимая запись загрузки');
  const key = 'spVideo:' + m.account + ':' + m.sha;
  if (m.op === 'journalGet') return {ok:true,record:(await chrome.storage.local.get(key))[key] || null};
  if (['journalClaim','journalComplete','journalRelease','journalForgetMissing'].includes(m.op)) {
    if (m.op !== 'journalForgetMissing' && !/^[a-f0-9-]{36}$/.test(m.claimId || '')) throw new Error('Недопустимый ID попытки');
    if (spVideoClaims.has(key)) throw new Error('Файл уже загружается в другой вкладке');
    spVideoClaims.add(key);
    try {
      const prior = (await chrome.storage.local.get(key))[key];
      if (m.op === 'journalForgetMissing') {
        if (!/^[1-9]\d{4,19}$/.test(m.publishedId || '') || prior?.state !== 'done' ||
            prior.id !== m.publishedId || !Number.isFinite(prior.at) || Date.now() - prior.at < 60000)
          throw new Error('Запись публикации изменилась или ещё проверяется.');
        await chrome.storage.local.remove(key);
        return {ok:true};
      }
      if (m.op === 'journalClaim') {
        if (prior) return {ok:true,claimed:false,record:prior};
        await chrome.storage.local.set({[key]:{state:'publishing',claimId:m.claimId,at:Date.now()}});
        return {ok:true,claimed:true};
      }
      if (!prior || prior.claimId !== m.claimId) throw new Error('Нет ожидающей попытки публикации');
      if (m.op === 'journalRelease') {
        if (prior.state !== 'publishing' || prior.id) throw new Error('Публикация уже создана');
        await chrome.storage.local.remove(key);
      } else {
        if (!/^[1-9]\d{4,19}$/.test(m.publishedId || '')) throw new Error('Недопустимый ID публикации');
        if (prior.id && prior.id !== m.publishedId) throw new Error('Публикация уже создана');
        await chrome.storage.local.set({[key]:{state:'done',claimId:m.claimId,id:m.publishedId,at:Date.now()}});
      }
      return {ok:true};
    } finally { spVideoClaims.delete(key); }
  }
  throw new Error('Неизвестное действие');
}
chrome.runtime.onMessage.addListener((m,sender,reply) => {
  if (m?.action !== 'spVideo') return;
  spVideoHandle(m,sender).then(reply).catch(error => reply({ok:false,error:error.message,code:error.code}));
  return true;
});

chrome.runtime.onConnect.addListener(port => {
  const match = /^sp-video-(owner|transfer):([a-f0-9-]{36})$/.exec(port.name);
  if (!match) return;
  const [,kind,key] = match,job = spVideoTransferTickets.get(key),sender = port.sender || {};
  const owner = kind === 'owner';
  const valid = job && job.expires >= Date.now() && sender.id === chrome.runtime.id &&
    (owner ? sender.tab?.id === job.tab && sender.frameId === 0 && /^https:\/\/steamcommunity\.com\/chat\/\?/.test(sender.url || '') && new URL(sender.url).searchParams.has('steamprofile_video') :
      !sender.tab && sender.url === chrome.runtime.getURL('video-transfer.html')+'#'+key);
  if (!valid || job[kind]) {port.disconnect();return;}
  job[kind] = port;job.expires = Date.now()+210000;
  const finish = result => {
    if (job.finished) return;
    job.finished = true;clearTimeout(job.timer);spVideoTransferTickets.delete(key);
    try {job.owner?.postMessage(result);} catch {}
    job.transfer?.disconnect();
    setTimeout(()=>job.owner?.disconnect(),0);
    void spVideoCloseTransfer();
  };
  const ready = () => {if(job.owner && job.transferReady && !job.announced){job.announced=true;job.owner.postMessage({ready:true});}};
  port.onMessage.addListener(async message => {
    if (job.finished) return;
    if (owner) {
      if (job.started || message?.op !== 'put' || !job.transferReady) return;
      job.started = true;
      try {
        const request = spVideoValidateUpload(message);
        if (!await chrome.permissions.contains({origins:[new URL(request.url).origin+'/*']}))
          throw Object.assign(new Error('Нет доступа расширения к хранилищу Steam Cloud'),{code:'CLOUD_PERMISSION'});
      } catch(error) {finish({ok:false,error:error.message,code:error.code});return;}
      if (job.finished) return;
      job.timer = setTimeout(()=>finish({ok:false,code:'CLOUD_TIMEOUT',error:'Steam Cloud не ответил вовремя.'}),195000);
      job.transfer.postMessage(message);
    } else if (message?.ready) {job.transferReady=true;ready();}
    else if (typeof message?.ok === 'boolean') finish(message);
    // Bounded transfer-document heartbeats keep the broker alive, not the fetch.
  });
  port.onDisconnect.addListener(()=>finish({ok:false,code:'EXTENSION_UNAVAILABLE',error:'Передача расширения прервана.'}));
  if (owner) spVideoOpenTransfer(key).catch(()=>finish({ok:false,code:'EXTENSION_UNAVAILABLE',error:'Не удалось открыть передачу расширения.'}));
  ready();
});
