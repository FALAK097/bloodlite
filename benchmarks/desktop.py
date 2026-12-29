"""Measure window map, then a keyboard-driven menu response in a private display."""

import os
import subprocess
import tempfile
import time
from pathlib import Path
from subprocess import check_output

import psutil
from common import digest, env, save
from Xlib import XK, X, display
from Xlib.ext import xtest

apps = Path(os.getenv("APPS", "/tmp/apps"))
bins = {
    "dbbrowser": apps / "usr/bin/sqlitebrowser",
    "studio": apps / "SQLiteStudio/sqlitestudio",
}
env0 = dict(
    os.environ,
    DISPLAY=":196",
    LD_LIBRARY_PATH=str(apps / "usr/lib/x86_64-linux-gnu"),
    QT_QPA_PLATFORM="xcb",
)


def disk(path):
    return sum(
        p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink()
    )


d = env()
d.update(
    browser="none",
    display="Xvfb 1440x900x24, physical refresh NOT MEASURED",
    binaries={k: digest(v) for k, v in bins.items()},
    packages={},
    samples=[],
)
for name, f in [
    ("dbbrowser", "sqlitebrowser.deb"),
    ("studio", "sqlitestudio-3.4.17-linux-x64.tar.xz"),
]:
    p = apps / f if (apps / f).exists() else Path("/tmp") / f
    if p.exists():
        d["packages"][name] = dict(bytes=p.stat().st_size, sha256=digest(p))
d["studio_tree"] = disk(bins["studio"].parent)

d["dbbrowser_install_bytes"] = (
    int(
        check_output(
            [
                "dpkg-deb",
                "-f",
                str(
                    apps / "sqlitebrowser.deb"
                    if (apps / "sqlitebrowser.deb").exists()
                    else Path("/tmp/sqlitebrowser.deb")
                ),
                "Installed-Size",
            ]
        )
    )
    * 1024
)
d["deps"] = {
    k: check_output(["ldd", v], env=env0, text=True).splitlines()
    for k, v in bins.items()
}
d["dbbrowser_bin"] = bins["dbbrowser"].stat().st_size


def attempt(name, home, state, i):
    a = dict(app=name, state=state, i=i)
    env = dict(
        env0,
        HOME=str(home),
        XDG_CONFIG_HOME=str(home / "config"),
        XDG_DATA_HOME=str(home / "data"),
        XDG_CACHE_HOME=str(home / "cache"),
    )
    t = time.perf_counter()
    p = subprocess.Popen(
        [bins[name]], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )

    def ms():
        return (time.perf_counter() - t) * 1000

    try:
        while ms() < 4000 and p.poll() is None:
            for w in root.query_tree().children:
                try:
                    if w.get_attributes().map_state != X.IsViewable:
                        continue
                    title = w.get_wm_name() or ""
                    if not title:
                        continue
                    geom = w.get_geometry()
                    if geom.width < 180 or geom.height < 80:
                        continue
                    a.update(
                        title=title, window=ms(), width=geom.width, height=geom.height
                    )

                    def key(sym, pressed):
                        xtest.fake_input(
                            x,
                            X.KeyPress if pressed else X.KeyRelease,
                            x.keysym_to_keycode(XK.string_to_keysym(sym)),
                        )
                        x.sync()

                    w.set_input_focus(X.RevertToParent, X.CurrentTime)
                    if title == "Language":
                        a["language_ms"] = ms()
                        time.sleep(0.25)
                        return a
                    # Require a newly mapped popup before treating the menu as responsive.
                    key("Alt_L", True)
                    key("f", True)
                    key("f", False)
                    key("Alt_L", False)
                    until = ms() + 600
                    while ms() < until:
                        pop = [
                            o
                            for o in root.query_tree().children
                            if o.id != w.id
                            and o.get_attributes().map_state == X.IsViewable
                            and o.get_attributes().override_redirect
                            and o.get_geometry().height > 75
                        ]
                        if pop:
                            a["menu"] = ms()
                            break
                        time.sleep(0.004)
                    time.sleep(0.25)
                    m = psutil.Process(p.pid).memory_full_info()
                    a.update(pss=m.pss, uss=m.uss, rss=m.rss, profile=disk(home))
                    return a
                except Exception as err:
                    a["reason"] = str(err)[:100]
            time.sleep(0.004)
        a["error"] = "no visible window"
        return a
    finally:
        if p.poll() is None:
            p.terminate()
        try:
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        if "error" in a:
            print(p.stderr.read()[:300])
        x.sync()
        while x.pending_events():
            x.next_event()


screen = subprocess.Popen(
    [apps / "usr/bin/Xvfb", ":196", "-screen", "0", "1440x900x24", "-nolisten", "tcp"],
    env=env0,
)
try:
    time.sleep(0.5)
    if screen.poll() is not None:
        raise RuntimeError("private display unavailable")
    x = display.Display(":196")
    root = x.screen().root
    root.change_attributes(event_mask=X.SubstructureNotifyMask)
    for i in range(-1, int(os.getenv("N", 30))):
        for name in list(bins)[:: 1 if i % 2 else -1]:
            with tempfile.TemporaryDirectory() as tmp:
                for phase in ["fresh", "repeat"]:
                    result = attempt(name, Path(tmp), phase, i)
                    d["samples"].append(result)
                    save("desktop", d)
                    if i < 0:
                        print(result, flush=True)
                    if "error" in result:
                        break
finally:
    screen.terminate()
    screen.wait()
