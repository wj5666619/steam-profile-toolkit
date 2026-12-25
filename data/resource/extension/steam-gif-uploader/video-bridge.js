// Isolated world: only Steam Chat can reach this narrow extension bridge.
(() => {
  if (window !== top || !new URL(location.href).searchParams.has('steamprofile_video')) return;
  let busy = false;
  const ownLang = [];
  async function transfer(message) {
    const grant = await chrome.runtime.sendMessage({action:'spVideo',op:'transferTicket'});
    if (!grant?.ok) return grant || {ok:false,code:'EXTENSION_UNAVAILABLE'};
    return new Promise(resolve => {
      const port = chrome.runtime.connect({name:'sp-video-owner:'+grant.ticket});
      let settled = false, timer;
      const finish = result => {
        if (settled) return;
        settled = true;clearTimeout(timer);port.disconnect();resolve(result);
      };
      timer = setTimeout(()=>finish({ok:false,code:'EXTENSION_TIMEOUT',error:'Не удалось открыть передачу расширения.'}),10000);
      port.onMessage.addListener(result => {
        if (result?.ready) {
          clearTimeout(timer);
          // Includes document setup/validation time beyond the actual PUT deadline.
          timer = setTimeout(()=>finish({ok:false,code:'CLOUD_TIMEOUT',error:'Steam Cloud не ответил вовремя.'}),200000);
          port.postMessage({op:'put',url:message.url,headers:message.headers,base64:message.base64});
        } else if (typeof result?.ok === 'boolean') finish(result);
      });
      port.onDisconnect.addListener(()=>finish({ok:false,code:'EXTENSION_UNAVAILABLE',error:'Передача расширения прервана.'}));
    });
  }
  window.addEventListener('message', async event => {
    const m = event.data;
    if (event.source !== window || event.origin !== 'https://steamcommunity.com' ||
        m?.channel !== 'sp-video-request' || !/^[a-f0-9-]{36}$/.test(m.id)) return;
    if (m.op === 'assets') {
      let lang = '';
      try { lang = String((await chrome.storage.local.get('lang')).lang || ''); } catch {}
      window.postMessage({channel:'sp-video-response',id:m.id,ok:true,lang,
        logo:chrome.runtime.getURL('icons/steamprofile.svg'),poster:chrome.runtime.getURL('icons/video-promo.png')},'https://steamcommunity.com');
      return;
    }
    if (m.op === 'setLang') {
      const lang = ['ru','en','de','tr','es','fr','pl','pt_BR'].includes(m.lang) ? m.lang : '';
      if (lang) { ownLang.push({lang, at:Date.now()}); try { await chrome.storage.local.set({lang, uploadPageLang:lang}); } catch {} }
      window.postMessage({channel:'sp-video-response',id:m.id,ok:!!lang},'https://steamcommunity.com');
      return;
    }
    if (!['put','journalGet','journalClaim','journalComplete','journalRelease','journalForgetMissing'].includes(m.op)) return;
    if (busy) {
      window.postMessage({channel:'sp-video-response',id:m.id,ok:false,code:'BRIDGE_BUSY',error:'Расширение ещё выполняет предыдущий запрос.'},'https://steamcommunity.com');
      return;
    }
    busy = true;
    let result;
    try { result = m.op === 'put' ? await transfer(m) : await chrome.runtime.sendMessage({...m, action:'spVideo'}); }
    catch { result = {ok:false,code:'EXTENSION_UNAVAILABLE',error:'Расширение отключено или перезапущено. Откройте загрузчик заново.'}; }
    finally { busy = false; }
    window.postMessage({channel:'sp-video-response', id:m.id, ...result}, 'https://steamcommunity.com');
  });
  // Follow the language chosen in the popup while the uploader is open.
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== 'local' || !changes.lang) return;
    const value = String(changes.lang.newValue || '');
    while (ownLang.length && Date.now() - ownLang[0].at > 3000) ownLang.shift();
    const own = ownLang.findIndex(item => item.lang === value);
    if (own >= 0) { ownLang.splice(own, 1); return; }
    window.postMessage({channel:'sp-video-lang',lang:value},'https://steamcommunity.com');
  });
})();
