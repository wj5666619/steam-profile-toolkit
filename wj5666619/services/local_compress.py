"""One short-lived browser-to-desktop transfer, bound to IPv4 loopback."""
import json
import os
import threading
import re
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


def is_transfer(link):
    """浏览器可能在协议主机名和查询参数之间补一个根路径。"""
    return link.startswith(("wj5666619://compress?", "wj5666619://compress/?"))


def receive(link, folder, cancelled, progress, exchange=None):
    url = urlsplit(link)
    params = parse_qs(url.query,strict_parsing=True,max_num_fields=4)
    key, origin, port, mb = [params[k][0] for k in ("key","origin","port","mb")]
    if (url.scheme != "wj5666619" or url.netloc != "compress" or url.path not in ("","/")
            or not re.fullmatch("[a-f0-9]{64}",key) or not 49000 <= int(port) < 64000
            or mb not in ("2","5","20","template") or not re.fullmatch(
                r"https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?|http://(?:127\.0\.0\.1|localhost):(?:5173|8135)",origin)):
        raise ValueError("压缩联动参数无效")
    paths = []
    errors = []
    deadline = time.monotonic()+75

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(4)

        def allowed(self):
            return (self.headers.get("Origin") == origin and
                    self.headers.get("Host") == "127.0.0.1:"+port)

        def reply(self,code,data=b""):
            self.send_response(code)
            self.send_header("Access-Control-Allow-Origin",origin)
            self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Private-Network","true")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            if self.allowed():
                self.reply(204)
            else:
                self.send_error(403)

        def do_GET(self):
            if self.allowed() and self.path == "/output/"+key[32:] and paths and exchange is not None:
                if "results" not in exchange:
                    return self.reply(202)
                results = exchange["results"]
                manifest = json.dumps([[ext,len(data)] for ext,data in results]).encode()
                self.reply(200,len(manifest).to_bytes(4,"big")+manifest+b"".join(data for _,data in results))
                exchange["sent"] = True
                exchange.pop("results",None)
            elif self.allowed() and self.path == "/ready":
                self.reply(200,key[:32].encode())
            else:
                self.send_error(403)

        def do_POST(self):
            if paths or not self.allowed() or self.path != "/receive/"+key[32:]:
                self.send_error(403)
                return
            try:
                total = int(self.headers["Content-Length"])
                if not 5 <= total <= 512*1024**2:
                    raise ValueError("请分批发送，每批小于 512 MB")
                n = int.from_bytes(self.rfile.read(4),"big")
                if not 1 <= n <= min(32768,total-4):
                    raise ValueError("文件列表异常")
                entries = json.loads(self.rfile.read(n))
                if not isinstance(entries,list) or not 1 <= len(entries) <= 5:
                    raise ValueError("每批最多 5 个文件")
                done = 4+n
                for i,(name,size) in enumerate(entries):
                    if type(size) is not int or size <= 0 or done+size > total:
                        raise ValueError("文件大小异常")
                    suffix = Path(name).suffix.lower()
                    if mb == "template":
                        if suffix != ".neko" or len(entries)!=1 or size>20*1024**2:
                            raise ValueError("仅支持单个 20 MB 以内的模板")
                    elif suffix not in (".png",".jpg",".jpeg",".gif",".webp",".mp4",".webm"):
                        raise ValueError("不支持的文件格式")
                    stem = re.sub(r"[^\w .()\-]","_",Path(name).stem)[:90].strip(". ")
                    dest = Path(folder)/str(i)/((stem if stem and not os.path.isreserved(stem) else "作品")+suffix)
                    dest.parent.mkdir(parents=True)
                    with dest.open("xb") as stream:
                        while size:
                            if cancelled() or time.monotonic()>deadline:
                                raise ValueError("已取消或传输超时")
                            block = self.rfile.read(min(size,1024*1024))
                            if not block:
                                raise ValueError("传输中断")
                            stream.write(block)
                            done += len(block)
                            size -= len(block)
                            progress(done,total)
                    with dest.open("rb") as f:
                        head = f.read(16)
                    if mb=="template":
                        paths.append(str(dest))
                        continue
                    if suffix in (".webm",".mp4"):
                        if not (head.startswith(bytes.fromhex("1a45dfa3")) if suffix==".webm" else head[4:8]==b"ftyp"):
                            raise ValueError("视频格式不匹配")
                    else:
                        from PIL import Image
                        with Image.open(dest) as im:
                            if im.format != {".jpg":"JPEG",".jpeg":"JPEG"}.get(suffix,suffix[1:].upper()) or im.width*im.height>32000000:
                                raise ValueError("图片格式或尺寸不符合要求")
                    paths.append(str(dest))
                if done != total:
                    raise ValueError("传输长度异常")
            except Exception as exc:
                errors.append(str(exc))
                self.reply(400)
                return
            self.reply(200)

    server = HTTPServer(("127.0.0.1",int(port)),Handler)
    def deliver():
        with server:
            end = time.monotonic()+600
            while not exchange.get("sent") and time.monotonic()<end:
                server.handle_request()
            exchange.clear()

    try:
        server.timeout = .25
        while not paths and not errors and not cancelled() and time.monotonic()<deadline:
            server.handle_request()
        if errors or not paths or cancelled():
            raise ValueError(errors[0] if errors else "未收到文件，请允许浏览器访问本地网络或手动拖入文件。")
        if mb=="template":
            return paths,0
        if exchange is not None:
            threading.Thread(target=deliver,daemon=True).start()
            return paths,int(mb)
        return paths,int(mb)
    finally:
        if exchange is None or errors or not paths or mb=="template" or cancelled():
            server.server_close()
