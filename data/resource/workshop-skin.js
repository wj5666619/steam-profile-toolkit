// wj5666619 presentation layer for the embedded Workshop page.
// No network, storage, file reads, or upload actions.
(() => {
  const host = document.querySelector('#sp-video-uploader');
  const root = host?.shadowRoot;
  if (!root || location.search.indexOf('steamprofile_video=workshop') < 0 ||
      root.querySelector('#neko-style')) return;
  const $ = selector => root.querySelector(selector);
  const all = selector => Array.from(root.querySelectorAll(selector));
  if (!['.brand','.top','.intro','aside','.promo','#list','#steps','#fileCount','#langList','#upload'].every($)) return;
  const style = document.createElement('style');
  style.id = 'neko-style';
  style.textContent = `
    :host{--bg:#0a1020;--panel:#131e33;--raise:#1b2942;--line:#273650;--line-2:#364b6a;
      --text:#eef5ff;--muted:#adc0db;--dim:#95abc9;--ok:#60dfc1;--sky:#7bdcff;
      font-family:"Segoe UI","Microsoft YaHei UI",sans-serif}
    .page{background:radial-gradient(ellipse at 78% 4%,#34326366,transparent 48%),
      radial-gradient(ellipse at 15% 19%,#10486755,transparent 44%),var(--bg)}
    .wrap{max-width:1168px;padding:0 32px 18px}
    .top{height:76px;border-color:#92b6e422}
    .neko-brand{display:flex;align-items:center;gap:10px;font-size:21px;letter-spacing:-.6px;font-weight:750}
    .neko-brand svg{width:46px;height:38px}
    .neko-brand small{font-size:11px;font-weight:600;letter-spacing:1.8px;color:var(--muted);
      border-left:1px solid var(--line-2);margin-left:6px;padding-left:16px}
    .lang-list,.lang-btn,.close{background:#152039;color:var(--text)}
    .intro{padding:34px 0 25px}
    h1{font-size:clamp(24px,3vw,32px);line-height:1.4;letter-spacing:.01em}
    .intro p{font-size:14px;line-height:1.75}
    .layout{grid-template-columns:minmax(0,1fr) minmax(310px,36%);gap:24px}
    .panel{border-radius:20px;background:linear-gradient(130deg,#182740,#121d32 70%);
      box-shadow:0 18px 48px #02091528;border-color:#89baff26}
    .panel-head{padding:19px 26px}
    .steps{width:100%;font-size:13px;letter-spacing:0;text-transform:none}
    .steps li:not(:last-child){flex:1}
    .steps li:not(:last-child)::after{flex:1;margin:0 6px;width:auto}
    .steps li::before{height:26px;width:26px}
    #steps[data-phase=phSelect] li:first-child::before,#steps[data-phase=phUpload] li:nth-child(2)::before{
      color:#0c2038;background:var(--sky);border:0;box-shadow:0 0 0 4px #70cfff16}
    .pick{border-radius:14px;min-height:218px;border:1.5px dashed #5687af;
      background:radial-gradient(ellipse at 50% 0%,#28609945,transparent 70%),#101c32}
    .pick:hover,.pick.drag{background-color:#1e3856;border-color:var(--sky)}
    .pick strong{font-size:18px}.browse,.req a,.text-link{color:var(--sky);text-decoration:none}
    .file-icon{background:#234364;color:var(--sky);border:1px solid #467098;width:50px;height:50px;border-radius:16px}
    .file-icon svg{width:24px;height:24px}
    .limits,.meta,.notice{color:var(--muted)}.limits{font-size:12px}
    .req{font-size:12px}.req span::after{content:" · "}
    .account{font-size:13px;line-height:1.7;overflow-wrap:anywhere}
    .account[data-connected=true]{color:#cce3fb}
    .primary,.secondary{border-radius:12px;font-size:15px;min-height:48px}
    .primary{background:linear-gradient(105deg,#74e1ed,#87baff);color:#071e36;font-weight:700}
    .primary:hover:not(:disabled){background:linear-gradient(105deg,#90f7fe,#a4cbff)}
    .primary:disabled{background:#293c55;color:#99b3cd}
    .list-heading{font-size:13px;letter-spacing:.03em;color:#c3dcfa;text-transform:none}
    .file{border-radius:12px;background:#0e192c;border-color:#293d58}
    .file img{background-color:#0b1424}.file .name{font-size:14px}
    img[data-asset=logo]:not([src]){display:none}
    .foot .brand{display:none}
    .list{gap:6px}
    @media(min-width:561px){
      .file img{width:44px;height:54px;padding:3px}
      .file>div{padding:6px 52px 6px 12px;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;column-gap:10px}
      .file .stage{margin:0;grid-area:1/2/3/3;max-width:160px}
      .file .steam-wait,.file progress{grid-column:1/-1}
      .file progress{margin-top:3px;height:3px}
      .file .meta{margin:0}
      .file:not([data-state]) progress{display:none}
      .list-heading{margin:14px 0 8px}
      .content:has(.compact){padding-top:14px;padding-bottom:16px}
    }
    .file[data-state=active]{border-color:#70d8ff}
    .file[data-state=active] progress::-webkit-progress-value{background:linear-gradient(90deg,#52c9ef,#aeabff)}
    .neko-preview{padding:22px}
    .neko-heading{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:17px}
    .neko-heading strong{font-size:16px}.neko-count{color:var(--sky);font-size:13px;font-weight:600}
    .neko-strip{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:0.64935%;
      overflow:hidden;border-radius:10px;background:#0b1427;position:relative}
    .neko-slot{position:relative;aspect-ratio:150/449;overflow:hidden;background:#1f3049;
      display:grid;place-items:center;color:#728bad;font-size:13px;font-variant-numeric:tabular-nums}
    .neko-slot img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
    .neko-slot[data-state=done]{border-bottom:3px solid var(--ok)}
    .neko-slot[data-state=active]{border-bottom:3px solid var(--sky)}
    .neko-slot[data-state=error]{border-bottom:3px solid var(--err)}
    .neko-art{display:block;width:100%;grid-column:1/-1}
    .neko-preview p{font-size:13px;line-height:1.75;margin-top:14px}
    .neko-tip{margin-top:18px;border-top:1px solid var(--line-2);padding-top:17px}
    .neko-tip strong{color:#9ee7f8;font-size:14px}.neko-tip p{margin-top:6px}
    .promo{display:flex;flex-wrap:wrap;align-items:center;gap:7px 15px;padding:15px 4px;
      box-shadow:none;border:0;background:none;border-radius:0}
    .promo .promo-media,.promo h2,.promo p,.promo .tag{display:none}
    .promo-copy{display:contents}.promo-brand{font-size:12px;color:var(--muted)}
    .promo-brand img{width:16px;height:16px}
    .promo-copy .secondary,.promo-copy .text-link{display:inline-flex;margin:0;padding:0;width:auto;
      min-height:24px;font-size:12px;line-height:1.5;background:none;border:0;color:var(--muted)}
    .promo a:hover{color:var(--sky)}
    .foot{margin-top:28px;color:var(--dim);border-color:var(--line);flex-wrap:wrap}
    .foot a{color:var(--muted)}.foot .brand{font-size:13px;gap:6px}.foot .brand img{width:20px;height:20px}
    .foot .badge{display:none}.foot .tld{color:inherit}
    @media(max-width:900px){.layout{grid-template-columns:minmax(0,1fr);gap:18px}
      aside{position:static}.neko-strip{max-width:450px;margin:auto}.wrap{max-width:740px;padding:0 18px 14px}}
    @media(max-width:560px){.wrap{padding:0 12px}.top{gap:5px;height:64px}
      .neko-brand{font-size:17px;gap:6px}.neko-brand svg{width:32px}.neko-brand small{display:none}
      .intro{padding:20px 4px}.content,.panel-head,.neko-preview{padding:15px}
      .steps,.steps li{gap:5px;font-size:12px}.steps li::before{width:20px;height:20px}
      .steps li:not(:last-child)::after{margin:0}.steps li{white-space:normal}
      .top-actions{gap:6px}.pick{padding:22px 8px}.lang-btn{padding:0 7px}
      .pick.compact{flex-wrap:wrap}.foot{gap:10px}.file .name{overflow-wrap:anywhere}}
  `;
  root.append(style);
  const brand = document.createElement('div');
  brand.className = 'neko-brand';
  brand.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
 <defs><linearGradient id="wg" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#4fd1e6"/><stop offset="1" stop-color="#a78bfa"/>
 </linearGradient></defs>
 <circle cx="50" cy="50" r="44" fill="url(#wg)" opacity=".92"/>
 <path d="M30 32 L40 66 L50 46 L60 66 L70 32" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>wj5666619<small>WORKSHOP</small>`;
  $('.foot').prepend($('.brand'));
  $('.top').prepend(brand);
  const panel = document.createElement('section');
  panel.className = 'panel neko-preview';
  panel.innerHTML = `<div class="neko-heading"><strong></strong><span class="neko-count"></span></div>
    <div class="neko-strip"></div><p class="neko-caption"></p>
    <div class="neko-tip"><strong></strong><p></p></div>`;
  $('aside').prepend(panel);
  const artwork = `<svg class="neko-art" viewBox="0 0 360 196" aria-hidden="true">
    <defs>
      <linearGradient id="nkSky" x2="0" y2="1"><stop stop-color="#1d3368"/><stop offset=".5" stop-color="#5464ac"/><stop offset=".82" stop-color="#fcac9f"/><stop offset="1" stop-color="#dbabca"/></linearGradient>
      <radialGradient id="nkHalo"><stop stop-color="#fffcd4" stop-opacity=".7"/><stop offset="1" stop-color="#e6bafd" stop-opacity="0"/></radialGradient>
      <pattern id="nkWindows" width="18" height="14" patternUnits="userSpaceOnUse"><path fill="#ffc994" d="M0 0h4v6H0z"/><path fill="#85c3fa" d="M9 5h3v4H9z"/></pattern>
    </defs>
    <path fill="url(#nkSky)" d="M0 0h360v196H0z"/>
    <circle cx="251" cy="64" r="96" fill="url(#nkHalo)"/><circle cx="251" cy="64" r="28" fill="#fff4db"/>
    <path fill="#fff" d="M36 46l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM108 20l1 4 4 1-4 1-1 4-1-4-4-1 4-1zM329 53l2 5 5 2-5 1-2 6-1-6-6-1 6-2zM159 53l-67 33 65-34z"/>
    <path stroke="#ffd3da" opacity=".6" d="M0 100h73m-42 4h83m128-16h101m-51 4h68M8 75h42"/>
    <path fill="#62568d" d="M0 126l40-20 28 15 45-15 29 12 53-9 22 14 63-18 30 15 50-16v92H0z"/>
    <path id="nkTown" fill="#25335c" d="M0 107h22v17h10V94h19v43h15v-12h27v15h10v-31h24v29h28v12h77v-23h29v-17h16v34h20v-20h11V92h16v31h24v-18h12v91H0z"/>
    <path fill="url(#nkWindows)" d="M34 98h14v34H34zM104 111h20v36h-20zM262 113h13v32h-13zM310 95h12v31h-12zM0 133h100v21H0zM298 131h62v21h-62z"/>
    <path fill="#101b35" d="M0 164h360v32H0zM0 155h65v10H0zM245 150h115v18H245z"/>
    <path stroke="#101b35" fill="none" stroke-width="2" d="M16 164V72m-11 9h23m-22 7h20M16 81q68 44 117 0m165 80V64m-9 8h19m-10 0q31 16 62 12"/>
    <path fill="#101b35" stroke="#f7bbaf" stroke-width="1.3" d="M155 164q-4-23 10-43-10-9-7-37l14 11q8-2 16 0l13-11q4 26-7 37 14 20 10 43"/>
    <path d="M190 160q20 6 35-4t22-3" stroke="#101b35" stroke-width="8" fill="none" stroke-linecap="round"/>
    <path stroke="#6adeda" stroke-width="5" d="M164 121q17 7 31 0" fill="none"/>
    <path fill="#68d9dc" d="M163 120q-14 7-32 0 12 13 34 6z"/>
    <path stroke="#0b1427" stroke-width="4" d="M72 0v196M144 0v196M216 0v196M288 0v196"/>
  </svg>`;
  const translations = {
    h1:'上传到创意工坊', intro:'选择作品后，wj5666619 会按文件名排序并依次上传。请保持此页面打开。',
    stepFiles:'选择文件',stepUpload:'上传中',stepDone:'完成',dropTitle:'将作品拖到这里',dropBrowse:'或点击选择文件',
    dropAgain:'重新选择文件',dropAgainNote:'将替换当前队列',limCount:'最多 5 个文件',limSize:'每个小于 5 MB',
    addCs2:'了解 SpaceWar',queueHeading:'上传队列',recheck:'检查连接',doneTitle:'上传完成',
    doneText:'进入个人资料的展柜设置，在「我的创意工坊展柜」中选择刚上传的文件并保存。',
    doneButton:'打开展柜设置 →',doneNext:'前往 SteamProfile 制作新作品 →',
    notice:'当前上传方式处于实验阶段，作品仅支持公开发布，之后可能无法修改可见性。',
    promoButton:'设计工具 ↗',promoCatalog:'浏览设计 ↗',footerPartner:'上传组件由 SteamProfile.io 提供'
  };
  const dynamic = new Map(Object.entries({
    'Upload to Steam':'上传到 Steam','Uploading design…':'正在上传…','Ready to upload':'等待上传',
    'Connecting to Steam…':'正在连接 Steam…','Steam Chat is not connected':'Steam 聊天尚未连接',
    'No internet connection':'当前网络不可用','Waiting for Steam…':'正在等待 Steam 响应…',
    'Steam is taking longer to respond. Keep this tab open — the upload will continue automatically.':'Steam 响应较慢，请保持页面打开，上传将自动继续。',
    'Checking file…':'正在检查文件…','Preparing upload…':'正在准备上传…','Sending file to Steam…':'正在发送文件…',
    'Confirming upload…':'正在确认上传…','Publishing to the Workshop…':'正在发布至创意工坊…',
    'Already uploaded':'已上传过','Uploaded':'已上传','Done':'完成',' · verifying…':' · 正在验证…',
    'Uploaded · check not finished':'已上传，验证尚未完成','Upload stopped':'上传已停止',
    'Uploading to your Steam account · files will be public and visible to everyone':'将发布至你的 Steam 账号，所有人均可见',
    'Open my Workshop items':'查看我的创意工坊物品','Check connection':'检查连接'
  }));
  const original = new WeakMap();
  let chinese = host.lang === 'en' || !host.lang;
  const zh = document.createElement('li');
  zh.innerHTML = '<button type="button" role="option" data-lang="zh">简体中文</button>';
  $('#langList').prepend(zh);
  function replace(node, text) {
    if (!node) return;
    const saved = original.get(node);
    const source = saved?.translated === node.nodeValue ? saved.source : node.nodeValue;
    const translated = chinese ? text ?? dynamic.get(source) ??
      source.replace(/^Uploading to (.+) · files will be public and visible to everyone$/, '发布账号  $1  ·  所有人均可见') : source;
    if (translated !== node.nodeValue) {
      original.set(node,{source,translated});
      node.nodeValue = translated;
    }
  }
  function localize(){
    for(const el of all('[data-i18n]')){
      const key = el.dataset.i18n;
      if(translations[key] && el.firstChild?.nodeType === 3) replace(el.firstChild,translations[key]);
    }
    for(const el of all('#account,#upload,.stage,.stage a,.steam-wait strong,.steam-wait span,#recoveryLink,#status')){
      for(const node of el.childNodes) if(node.nodeType === 3) replace(node);
    }
    replace($('#langCurrent').firstChild,'简体中文');
    for(const b of all('[data-lang]')) b.setAttribute('aria-selected',String(b.dataset.lang === (chinese?'zh':host.lang.replace('-','_'))));
  }
  function correctCount(){
    const counter = all('#list .file').length + ' / 5';
    if ($('#fileCount').textContent !== counter) $('#fileCount').textContent = counter;
    $('.neko-count').textContent = counter;
  }
  function preview(){
    const images = all('#list .file > img');
    correctCount();
    $('.neko-heading strong').textContent = chinese?'展柜预览':'Workshop preview';
    $('.neko-caption').textContent = chinese?
      (images.length?'按当前队列从左至右排列，仅供预览。':'示例图 · 选择文件后，在这里检查五张图的拼接顺序。'):
      (images.length?'Queue order, from left to right.':'Example · Choose files to preview the order.');
    $('.neko-tip strong').textContent = chinese?'上传之后':'After uploading';
    $('.neko-tip p').textContent = chinese?'在 Steam 个人资料中编辑「我的创意工坊展柜」，按预览顺序选择作品并保存。':
      'Edit My Workshop Showcase on your Steam profile. Select the items in order and save.';
    const strip = $('.neko-strip');
    if (!images.length) {strip.innerHTML = artwork;return}
    const slots = Array.from({length:5},(_,i)=>{
      const slot = document.createElement('div');
      slot.className = 'neko-slot';
      if (images[i]) {
        const image = images[i].cloneNode(false);
        image.alt = images[i].parentElement.querySelector('.name')?.textContent || '';
        slot.append(image);
      } else slot.textContent = '0'+(i+1);
      return slot;
    });
    strip.replaceChildren(...slots);
    paintStates();
  }
  function paintStates(){
    const slots = all('.neko-slot');
    all('#list .file').forEach((row,i)=>{if(slots[i])slots[i].dataset.state = row.dataset.state || ''});
  }
  $('#langList').addEventListener('click',event=>{
    const choice = event.target.closest('[data-lang]');
    if(!choice)return;
    chinese = choice.dataset.lang === 'zh';
    if(chinese && host.lang !== 'en') $('#langList [data-lang=en]').click();
    chinese = choice.dataset.lang === 'zh';
    localize(); preview();
  });
  const observer = new MutationObserver(records=>{
    if (records.some(r=>r.target===host && host.lang!=='en')) chinese=false;
    if (records.some(r=>r.target===$('#list') || r.target===host)) preview();
    else if (records.some(r=>r.target===$('#fileCount'))) correctCount();
    paintStates();
    localize();
  });
  for (const selector of ['.top-actions','.intro','.layout > div:first-child','.promo','.foot'])
    observer.observe($(selector),{childList:true,subtree:true,attributes:true,attributeFilter:['data-state']});
  observer.observe(host,{attributes:true,attributeFilter:['lang']});
  preview();
  localize();
})();
