import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import psutil

sys.path.insert(0, str(Path.cwd()))
from playwright.sync_api import sync_playwright

from serve import Handler

B = Path("benchmarks")
R = Path(os.getenv("RESULTS", B / "results"))
R.mkdir(parents=True, exist_ok=True)
F = B / "fixtures"
F.mkdir(exist_ok=True, parents=True)
exe = os.getenv("CHROMIUM", "/usr/bin/chromium")


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sh(cmd):
    return subprocess.check_output(cmd.split(), text=True).strip()


def env():
    return dict(
        start=stamp(),
        commit=os.getenv("SOURCE_COMMIT") or sh("git rev-parse HEAD"),
        build={str(p): digest(p) for p in Path("dist").rglob("*") if p.is_file()},
        cpu=next(
            x.split(":")[1].strip()
            for x in Path("/proc/cpuinfo").read_text().splitlines()
            if "model name" in x
        ),
        logical=os.cpu_count(),
        physical=psutil.cpu_count(False),
        cpu_quota=Path("/sys/fs/cgroup/cpu.max").read_text().strip(),
        ram_available=psutil.virtual_memory().available,
        ram_limit=Path("/sys/fs/cgroup/memory.max").read_text().strip(),
        os=platform.freedesktop_os_release()["PRETTY_NAME"],
        kernel=platform.release(),
        browser=sh(exe + " --version"),
        display="headless, physical refresh NOT MEASURED",
        blood="0.0.26 9278c48e",
        web="49f7dca595840836a4edbdd2894113de9f5e3cd0",
        bsqlite="3a4ccc4d53ec1cc0ef19a541a2c35c416b14af9d",
        flags="wasm32 --cdylib --release / web --opt z, LLVM 19.1.7"
        + (
            " / Binaryen 123 -Oz --all-features" if Path("optimize.sh").exists() else ""
        ),
        network="loopback",
        python=platform.python_version(),
        sqlite=__import__("sqlite3").sqlite_version,
        node=sh("node -v"),
    )


def save(name, d):
    d["end"] = stamp()
    (R / (name + ".json")).write_text(json.dumps(d, indent=1, allow_nan=False) + "\n")


class Quiet(Handler):
    def log_message(self, *args):
        pass


@contextmanager
def browser(handler=Quiet):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=exe, args=["--disable-extensions"])
        page = br.new_context(viewport={"width": 1440, "height": 900}).new_page()
        page.set_default_timeout(9000)
        try:
            yield br, page, "http://127.0.0.1:%d/" % server.server_port
        finally:
            br.close()
            server.shutdown()


def tree():
    procs = [
        p
        for p in psutil.Process().children(recursive=True)
        if p.name() in ("chromium", "chrome") and p.status() != "zombie"
    ]
    total = dict(pss=0, uss=0, rss_sum=0, cpu_s=0, processes=0)
    for p in procs:
        try:
            m = p.memory_full_info()
            t = p.cpu_times()
            total["cpu_s"] += t.user + t.system
            total["pss"] += m.pss
            total["uss"] += m.uss
            total["rss_sum"] += m.rss
            total["processes"] += 1
        except psutil.NoSuchProcess:
            pass
    return total
