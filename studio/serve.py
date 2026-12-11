"""Stüdyo sunucusu: studio/ klasörünü yerelde sunar ve dışa aktarılan kareleri app/assets/'e yazar.

Kullanım:  python3 studio/serve.py            → http://127.0.0.1:8765
           python3 studio/serve.py --assets DIR  (deneme için başka klasöre yaz)

Yalnızca 127.0.0.1'e bağlanır; internete açılmaz. Yalnızca Python standart kütüphanesi.
POST /export/<ad>  gövde: {"png": "<base64>", "json": {...sözleşme JSON'u...}}
"""
import argparse
import base64
import json
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
ROOT = STUDIO.parent
NAME_RE = re.compile(r"^[a-z0-9_]+$")
PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_BODY = 8 * 1024 * 1024


def write_export(assets: Path, name: str, payload: dict) -> None:
    if not NAME_RE.fullmatch(name):
        raise ValueError("geçersiz ad")
    meta = payload["json"]
    if meta.get("name") != name:
        raise ValueError("JSON adı URL adıyla aynı değil")
    png = base64.b64decode(payload["png"], validate=True)
    if not png.startswith(PNG_SIG):
        raise ValueError("PNG değil")
    width = int.from_bytes(png[16:20], "big")
    height = int.from_bytes(png[20:24], "big")
    if width != meta["frame_w"] * len(meta["frames"]) or height != meta["frame_h"]:
        raise ValueError("PNG boyutu JSON ile uyuşmuyor")
    assets.mkdir(parents=True, exist_ok=True)
    (assets / f"{name}.png").write_bytes(png)
    (assets / f"{name}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    man_path = assets / "manifest.json"
    man = json.loads(man_path.read_text()) if man_path.exists() else {"version": 1, "animations": []}
    if name not in man["animations"]:
        man["animations"].append(name)
    man_path.write_text(json.dumps(man, indent=1) + "\n")


class Handler(SimpleHTTPRequestHandler):
    assets: Path = ROOT / "app" / "assets"

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        snap = re.fullmatch(r"/(snap|onizleme)/([a-z0-9_-]+)", self.path)
        if snap:
            # İnceleme görüntüsü: yalnızca studio/local/snaps/ altına (Git'e girmez).
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            data = base64.b64decode(body["png"])
            if not data.startswith(PNG_SIG):
                self.send_error(400)
                return
            out = STUDIO / "local" / ("snaps" if snap.group(1) == "snap" else "onizleme")
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{snap.group(2)}.png").write_bytes(data)
            if isinstance(body.get("json"), dict):  # isteğe bağlı kare bilgisi (süre, dx) — GIF önizleme için
                (out / f"{snap.group(2)}.json").write_text(json.dumps(body["json"]))
            self.send_response(200)
            self.end_headers()
            return
        m = re.fullmatch(r"/export/([a-z0-9_]+)", self.path)
        if not m:
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > MAX_BODY:
            self.send_error(413)
            return
        try:
            payload = json.loads(self.rfile.read(length))
            write_export(self.assets, m.group(1), payload)
        except (ValueError, KeyError, TypeError) as e:
            self.send_response(400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(str(e).encode())
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, fmt, *args):
        if "POST" in (str(args[0]) if args else ""):  # 404 vb. durumlarda args[0] HTTPStatus olabilir
            sys.stderr.write("%s\n" % (fmt % args))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--assets", type=Path, default=ROOT / "app" / "assets")
    a = ap.parse_args()
    Handler.assets = a.assets.resolve()
    httpd = ThreadingHTTPServer(("127.0.0.1", a.port), partial(Handler, directory=str(STUDIO)))
    print(f"Stüdyo: http://127.0.0.1:{a.port}/  (kareler → {Handler.assets})", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
