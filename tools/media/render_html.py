#!/usr/bin/env python3
"""Draw a local HTML page to a PNG with headless Chrome: never a window, never the network.

    tools/media/render_html.py PAGE.html OUT.png WIDTHxHEIGHT [--scale N]

For pictures that are designed rather than captured (a store feature graphic, a social
card): the page is the source, committed beside the picture, and this draws it the same
way every time. Chrome runs with its own throwaway profile, no GPU, scrollbars hidden,
and DISPLAY and WAYLAND_DISPLAY removed, so nothing reaches the desktop it runs on.
CHROME (default: google-chrome-stable, chromium) picks the browser.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    page, out, size = Path(argv[0]).resolve(), Path(argv[1]).resolve(), argv[2]
    scale = argv[argv.index("--scale") + 1] if "--scale" in argv else "1"
    w, h = size.lower().split("x")
    chrome = os.environ.get("CHROME") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    if not chrome:
        print("render_html: no Chrome or Chromium", file=sys.stderr)
        return 2
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="render-html.") as prof:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                            "--no-default-browser-check", f"--user-data-dir={prof}", "--allow-file-access-from-files",
                            "--force-color-profile=srgb", f"--force-device-scale-factor={scale}",
                            "--virtual-time-budget=3000", f"--window-size={w},{h}", f"--screenshot={out}",
                            page.as_uri()], env=env, capture_output=True, text=True)
    if r.returncode or not out.is_file():
        print(r.stderr[-2000:], file=sys.stderr)
        return 1
    print(f"render_html: {out} ({w}x{h} at {scale}x)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
