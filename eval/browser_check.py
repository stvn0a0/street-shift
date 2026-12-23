"""Run the matcher in the installed Edge on 50 real patches: python -m eval.browser_check"""

import functools
import html
import http.server
import json
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np

from core.build import build
from streetshift import fast
from streetshift.dataset import grid_points
from streetshift.early import BY_NAME
from streetshift.fetch import load_area

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".wasm": "application/wasm"}

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    a, b = (load_area(BY_NAME["Laguna Beach hills"], year).astype(np.float32) for year in (2022, 2024))
    x, y = grid_points(a.shape)
    pick = np.random.default_rng(0).choice(len(x), 50, replace=False)
    x, y = x[pick], y[pick]
    want = fast.match(a, b, x, y)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        for file in ("check.html", "match.mjs"):
            shutil.copy(Path("web") / file, folder)
        shutil.copy(build()[1], folder / "matcher.wasm")
        cuts = np.stack([[p[j - 65 : j + 65, i - 65 : i + 65] for p in (a, b)] for i, j in zip(x, y)])
        (folder / "cuts.bin").write_bytes(cuts.astype("<f4").tobytes())
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        out = subprocess.run([EDGE, "--headless=new", "--disable-gpu", f"--user-data-dir={folder / 'profile'}", "--window-size=390,844",
                              "--virtual-time-budget=20000", "--dump-dom", f"http://127.0.0.1:{server.server_port}/check.html"],
                             capture_output=True, text=True, timeout=90)
        server.shutdown()
    found = re.search(r'<p id="out">(\{.*?)</p>', out.stdout, re.S)
    if not found:
        raise SystemExit("the page gave no answer")
    page = json.loads(html.unescape(found[1]))
    got = np.array(page["answers"])
    print(f"Edge, window {page['width']} pixels wide, {len(got)} patches: largest shift gap {np.abs(got[:, :2] - want.shift).max():.1e} pixel,"
          f" largest ratio gap {np.abs(got[:, 2] / want.ratio - 1).max():.1e}")
