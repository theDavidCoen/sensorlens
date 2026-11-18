#!/usr/bin/env python3
"""Local simulation of the SensorLens nginx vhost (tests only).
Reads the locations from deploy/nginx/sensorlens and the headers from
deploy/nginx/snippets/sensorlens-security-headers.conf, and serves a directory acting as
/obiettivi/ (site/, or $ROOT) over HTTPS on 127.0.0.1:8443 with a self-signed certificate.
nginx rules reproduced: "=" exact matches, then "^~" prefixes, then regexes in order,
otherwise the "/" location (404). GET/HEAD only (405 otherwise)."""
import re, ssl, sys, os, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
BASE=os.path.dirname(os.path.abspath(__file__))
PKG=os.environ.get("NGINX_DIR",os.path.join(BASE,"../../deploy/nginx"))
ROOT=os.environ.get("ROOT",os.path.join(BASE,"../../site"))
conf=open(os.path.join(PKG,"sensorlens")).read()
hdr=open(os.path.join(PKG,"snippets","sensorlens-security-headers.conf")).read()
SEC=re.findall(r'^add_header\s+(\S+)\s+"([^"]*)"\s+always;',hdr,re.M)
srv=conf[conf.index("    listen 443 ssl;\n    http2 on;"):]
LOC=[]
for m in re.finditer(r'^\s*location\s+(=|\^~|~\*|~)?\s*(\S+)\s*\{(.*?)^\s*\}',srv,re.M|re.S):
    mod,pat,body=m.group(1) or "",m.group(2),m.group(3)
    ret=re.search(r'return\s+(\d+);',body)
    pp=re.search(r'proxy_pass\s+http://sensorlens_backend(\S+);',body)
    cc=re.search(r'add_header\s+Cache-Control\s+"([^"]+)"',body)
    LOC.append(dict(mod=mod,pat=pat,ret=int(ret.group(1)) if ret else None,pp=pp.group(1) if pp else None,cc=cc.group(1) if cc else None,sec="sensorlens-security-headers" in body))
def route(path):
    for L in LOC:
        if L["mod"]=="=" and L["pat"]==path: return L
    best=None
    for L in LOC:
        if L["mod"]=="^~" and path.startswith(L["pat"]) and (not best or len(L["pat"])>len(best["pat"])): best=L
    if best: return best
    for L in LOC:
        if L["mod"] in ("~*","~") and re.search(L["pat"],path,re.I if L["mod"]=="~*" else 0): return L
    for L in LOC:
        if L["mod"]=="" and path.startswith(L["pat"]): return L
mimetypes.add_type("application/manifest+json",".webmanifest"); mimetypes.add_type("text/javascript",".js")
mimetypes.add_type("image/avif",".avif"); mimetypes.add_type("image/webp",".webp")
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _go(self,body=True):
        path=self.path.split("?")[0]
        L=route(path)
        if L is None or L["ret"]:
            self.send_response(L["ret"] if L else 404); self.send_header("Content-Length","0"); self.end_headers(); return
        up=L["pp"].replace("$uri",path)
        assert up.startswith("/obiettivi/") or up=="/obiettivi/"
        rel=up[len("/obiettivi/"):] or "index.html"
        fp=os.path.normpath(os.path.join(ROOT,rel))
        if os.path.isdir(fp): fp=os.path.join(fp,"index.html")
        if not os.path.isfile(fp):
            self.send_response(404); self.send_header("Content-Length","0"); self.end_headers(); return
        data=open(fp,"rb").read()
        self.send_response(200)
        self.send_header("Content-Type",(mimetypes.guess_type(fp)[0] or "application/octet-stream"))
        self.send_header("Content-Length",str(len(data)))
        if L["sec"]:
            for k,v in SEC: self.send_header(k,v)
        self.send_header("Cache-Control",L["cc"] or "no-cache")
        self.end_headers()
        if body: self.wfile.write(data)
    def do_GET(self): self._go(True)
    def do_HEAD(self): self._go(False)
    def _405(self): self.send_response(405); self.send_header("Content-Length","0"); self.end_headers()
    do_POST=do_PUT=do_DELETE=do_OPTIONS=_405
if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8443
    s=ThreadingHTTPServer(("127.0.0.1",port),H)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(os.environ.get("CERT","/tmp/sl-cert.pem"),os.environ.get("KEY","/tmp/sl-key.pem"))
    s.socket=ctx.wrap_socket(s.socket,server_side=True)
    print("locations:",len(LOC),flush=True); s.serve_forever()
