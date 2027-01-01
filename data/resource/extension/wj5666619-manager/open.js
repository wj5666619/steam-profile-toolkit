document.querySelector('button').onclick = async () => {
  try {
    const [tab] = await chrome.tabs.query({active:true, currentWindow:true});
    if (!/^https:\/\/steamcommunity\.com\/(profiles|id)\/[^/?#]+\/?([?#]|$)/.test(tab.url)) return;
    await chrome.scripting.executeScript({
      target:{tabId:tab.id}, world:'MAIN', files:['manager.js']
    });
    // Supply the packaged image without exposing extension resources to websites.
    const icon = document.querySelector('header img');
    await icon.decode();
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 128;
    canvas.getContext('2d').drawImage(icon, 0, 0, 128, 128);
    await chrome.scripting.executeScript({
      target: {tabId:tab.id},
      func: src => {
        const logo = document.getElementById('neko-workshop')?.shadowRoot?.querySelector('#neko-logo');
        if (logo) logo.src = src;
      },
      args: [canvas.toDataURL()]
    });
    window.close();
  } catch {
    document.querySelector('#info').textContent='打开失败，请刷新自己的 Steam 社区主页后重试。';
  }
};
