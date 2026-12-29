"""Add local shared-library links to an isolated Playwright test installation only."""

import os
from pathlib import Path

root = Path(os.environ["PLAYWRIGHT_BROWSERS_PATH"])
libs = Path("benchmarks/tools/webkit/usr/lib/x86_64-linux-gnu")
for folder in root.glob("webkit-*/minibrowser-*/sys/lib"):
    for lib in libs.glob("*.so*"):
        if not (folder / lib.name).exists():
            (folder / lib.name).symlink_to(lib.absolute())
