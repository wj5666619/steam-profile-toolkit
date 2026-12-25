"""Run python tests/workshop_auto.py <msedgedriver.exe> with Edge installed."""
from pathlib import Path
import sys
import tempfile
from PIL import Image
from selenium import webdriver
from selenium.webdriver.edge.service import Service

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wj5666619.services.workshop import uploaders

plugin = ROOT / "data/resource/extension/steam-gif-uploader"
ui = (plugin / "video-ui.js").read_text("utf8")
# Use the real connection timer and file processing. Never execute a publication.
ui = ui.replace("checkConnection(); loadAssets();", """
  bridgeReady = true;
  window.ready = () => {
    window.g_FriendsUIApp={m_CMInterface:{BIsConnected:()=>true,m_bLoggedOn:true,
      m_steamid:{ConvertTo64BitString:()=>'offline'}}};
    checkConnection();
  };

  $('upload').onclick = event => {
    window.clicks.push([event.isTrusted, !event.target.disabled,
      [...shadow.querySelectorAll('#list .name')].map(n=>n.textContent)]);
    $('success').hidden = false;
  };
  checkConnection();
""")
assert "checkConnection(); loadAssets();" not in ui
opts = webdriver.EdgeOptions()
opts.add_argument("--headless=new")
opts.add_argument("--disable-background-networking")
opts.add_argument("--host-resolver-rules=MAP * ~NOTFOUND")
driver = webdriver.Edge(service=Service(sys.argv[1]), options=opts)
try:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "index.html"
        page.write_text("<!doctype html><body></body>")
        uploaders.CHAT_WORKSHOP_URL = page.as_uri() + "?steamprofile_video=workshop"
        paths = []
        for i in (10,2,1,3,4):
            p = page.parent / f"测试 {i}.png"
            Image.new("RGB", (100,100), (i,0,0)).save(p)
            paths.append(str(p))
        w = uploaders.UploadWorker(paths, "edge", "")
        progress = []
        w.progress_sig.connect(lambda value, _: progress.append(value))
        w._new_driver = lambda _: driver
        def mount(d):
            d.execute_script("window.clicks=[];")
            d.execute_script((plugin / "video-image.js").read_text("utf8") + "\n" + ui)
        w._enlarge_window = mount
        orig = w._wait_for
        def wait(cond, timeout, msg):
            def poll(d):
                global reloaded
                result = cond(d)
                if not result and progress[-1] == 45 and d.execute_script("""
                    const root = document.querySelector('#sp-video-uploader').shadowRoot;
                    return root.querySelector('#neko-style') !== null &&
                      root.querySelectorAll('#list .name').length === 5 && !window.clicks.length;
                """):
                    if mode == "reload" and not reloaded:
                        reloaded = True
                        d.refresh()
                        mount(d)
                    elif mode == "cancel":
                        w._cancelled = True
                    elif mode == "remove":
                        d.execute_script("document.querySelector('#sp-video-uploader').shadowRoot.querySelector('.remove').click()")
                    else:
                        d.execute_script("window.ready()")
                return result
            return orig(poll, min(6,timeout), msg)
        w._wait_for = wait
        for mode in ("delay", "reload", "remove", "cancel"):
            progress.clear()
            reloaded = False
            try:
                w._run_workshop_chat(paths)
            except RuntimeError as exc:
                reason = {"remove":"队列已更改", "cancel":"已取消"}.get(mode)
                if not reason or reason not in str(exc):
                    raise
            clicks = driver.execute_script("return window.clicks")
            assert clicks == ([] if mode in ("remove", "cancel") else [
                [True, True, [f"测试 {i}.png" for i in (1,2,3,4,10)]]
            ]), clicks
            assert reloaded == (mode == "reload")
            print(mode, "OK")
finally:
    driver.quit()

