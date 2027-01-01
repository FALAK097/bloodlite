from pathlib import Path
import base64
import gzip
import json
import hashlib
import shutil
from fixture import demo, query


def leb(n):
    return bytes([n]) if n < 128 else bytes([128 + n % 128]) + leb(n // 128)


def bounded(data):
    # Cap the single defined memory. Reject changes in the compiler's memory layout.
    pos = 8

    def uint():
        nonlocal pos
        value = shift = 0
        while True:
            c = data[pos]
            pos += 1
            value |= (c & 127) << shift
            if c < 128:
                return value
            shift += 7

    while pos < len(data):
        start = pos
        section = uint()
        length = uint()
        end = pos + length
        if section == 5:
            assert uint() == 1
            flags = uint()
            minimum = uint()
            maximum = min(uint(), 6144) if flags == 1 else 6144
            assert flags in (0, 1) and pos == end and minimum <= maximum
            body = bytes([1, 1]) + leb(minimum) + leb(maximum)
            return data[:start] + bytes([5]) + leb(len(body)) + body + data[end:]
        pos = end
    raise ValueError("Missing memory")


def encode(data):
    return json.dumps(base64.b64encode(data).decode())


out = Path("dist")
assets = out / "assets"
assets.mkdir(parents=True, exist_ok=True)


def emit(data, ext):
    name = hashlib.sha256(data).hexdigest()[:20] + "." + ext
    (assets / name).write_bytes(data)
    return "assets/" + name


worker = Path("bridge.js").read_text() + Path("worker.js").read_text()
ui = (
    Path("patcher.js").read_text()
    + "\nconst chromeBytes="
    + encode(bounded(Path("chrome.wasm").read_bytes()))
    + ";\n"
)
js = (
    "/* Bloodlite launch build · local-only SQLite viewer */\n"
    + ui
    + "const binary="
    + encode(gzip.compress(bounded(Path("engine.wasm").read_bytes()), compresslevel=9, mtime=0))
    + ", sample="
    + encode(gzip.compress(demo(), compresslevel=9, mtime=0))
    + ", workerSource="
    + json.dumps(worker)
    + ";\n"
    + Path("host.js").read_text()
    + Path("workspace.js").read_text()
)
html = (
    Path("index.html")
    .read_text()
    .replace("host.js", emit(js.encode(), "js"))
    .replace("style.css", emit(Path("style.css").read_bytes(), "css"))
    .replace("DEMO_SQL", query.strip())
)
(out / "index.html").write_text(html)
not_found = Path("404.html").read_text().replace("404.css", emit(Path("404.css").read_bytes(), "css"))
(out / "404.html").write_text(not_found)
for name in ("_headers", "icon.svg", "robots.txt", "sitemap.xml"):
    shutil.copy(name, out)
for file in assets.iterdir():
    if file.name not in html and file.name not in not_found:
        file.unlink()
