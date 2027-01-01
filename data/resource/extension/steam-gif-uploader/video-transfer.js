// The document owns the fetch: an MV3 worker cannot await a slow HTTP response.
async function spVideoTransfer(m,signal) {
  const request = spVideoValidateUpload(m);
  const deadline = AbortSignal.timeout(spVideoTransferDeadline(request.body.length));
  let combined = deadline,abort;
  if (signal) {
    const controller = new AbortController();combined=controller.signal;abort=()=>controller.abort();
    for (const source of [signal,deadline]) {if(source.aborted)abort();else source.addEventListener('abort',abort,{once:true});}
  }
  let response;
  try { response = await fetch(request.url,{method:'PUT',headers:request.headers,body:new Blob([request.body],{type:request.headers.get('content-type') || ''}),
    credentials:'omit',redirect:'error',signal:combined}); }
  catch (error) { throw Object.assign(new Error('Steam Cloud недоступен. Проверьте соединение и доступ расширения к хранилищу.'),
    {code:deadline.aborted || error.name === 'TimeoutError' || error.name === 'AbortError' ? 'CLOUD_TIMEOUT' : 'CLOUD_NETWORK'}); }
  finally {if(abort)for(const source of [signal,deadline])source.removeEventListener('abort',abort);}
  if (![200,201,204].includes(response.status)) throw Object.assign(new Error('Steam Cloud: HTTP ' + response.status),{code:'CLOUD_HTTP_' + response.status});
  return {ok:true,status:response.status};
}

if (typeof window !== 'undefined' && /^[a-f0-9-]{36}$/.test(location.hash.slice(1))) {
  const port = chrome.runtime.connect({name:'sp-video-transfer:'+location.hash.slice(1)}),abort = new AbortController();
  let started = false,heartbeat;
  port.onDisconnect.addListener(()=>{clearInterval(heartbeat);abort.abort();});
  port.onMessage.addListener(async message => {
    if (started || message?.op !== 'put') return;
    started = true;
    heartbeat = setInterval(()=>{try{port.postMessage({ping:true});}catch{abort.abort();clearInterval(heartbeat);}},15000);
    try {port.postMessage(await spVideoTransfer(message,abort.signal));}
    catch(error) {try{port.postMessage({ok:false,error:error.message,code:error.code});}catch{}}
    finally {clearInterval(heartbeat);}
  });
  port.postMessage({ready:true});
}
