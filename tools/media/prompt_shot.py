#!/usr/bin/env python3
"""The README's picture of mehshell's prompt styles, drawn headlessly.

    python3 tools/media/prompt_shot.py OUT.png [--bin PATH]

mehshell's own `preview` (the prompt it would draw, with colour) runs in a pseudo-terminal for
each style (lean, classic, rainbow, and rainbow after a failed command), in a throwaway home
with a made-up Go project, `~/projects/drift-atlas` on a `main` branch. The clock is set to
08:15:00 PM so the picture is the same every time. The escapes become HTML, which headless
Chrome draws in MesloLGS Nerd Font Mono on a dark terminal background
(tools/media/render_html.py). No terminal window opens and nothing of this machine is shown.
"""
import html
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SGR = re.compile(r"\x1b\[([0-9;]*)m")
CLOCK = re.compile(r"\d{1,2}:\d{2}:\d{2}(?:\x1b\[[0-9;]*m)*[\s\u00a0\u202f]*(?:\x1b\[[0-9;]*m)*[AP]M")
BG, FG = "#0d1117", "#c9d1d9"
BASE16 = ["#1c1c1c", "#e05561", "#8cc265", "#d18f52", "#4aa5f0", "#c162de", "#42b3c2", "#d7dae0",
          "#4f5666", "#ff616e", "#a5e075", "#f0a45d", "#4dc4ff", "#de73ff", "#4cd1e0", "#e6e6e6"]


def xterm(n: int) -> str:
    if n < 16:
        return BASE16[n]
    if n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (steps[n // 36], steps[(n // 6) % 6], steps[n % 6])
    v = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (v, v, v)


def to_html(text: str) -> str:
    out, fg, bg, bold, pos = [], None, None, False, 0

    def emit(s):
        if not s:
            return
        style = []
        if fg:
            style.append(f"color:{fg}")
        if bg:
            style.append(f"background:{bg}")
        if bold:
            style.append("font-weight:700")
        out.append(f'<span style="{";".join(style)}">{html.escape(s)}</span>' if style else html.escape(s))

    for m in SGR.finditer(text):
        emit(text[pos:m.start()])
        pos = m.end()
        codes = [int(c) if c else 0 for c in m.group(1).split(";")]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                fg = bg = None
                bold = False
            elif c == 1:
                bold = True
            elif c == 39:
                fg = None
            elif c == 49:
                bg = None
            elif c in (38, 48) and i + 1 < len(codes):
                if codes[i + 1] == 5 and i + 2 < len(codes):
                    colour = xterm(codes[i + 2])
                    i += 2
                elif codes[i + 1] == 2 and i + 4 < len(codes):
                    colour = "#%02x%02x%02x" % tuple(codes[i + 2:i + 5])
                    i += 4
                else:
                    colour = None
                if c == 38:
                    fg = colour
                else:
                    bg = colour
            elif 30 <= c <= 37:
                fg = BASE16[c - 30]
            elif 40 <= c <= 47:
                bg = BASE16[c - 40]
            i += 1
    emit(text[pos:])
    return "".join(out)


def preview(binary: str, home: str, cwd: str, *args: str) -> str:
    env = {"PATH": "/usr/bin:/bin", "HOME": home, "TERM": "xterm-kitty", "COLORTERM": "truecolor", "LANG": "C.UTF-8"}
    cmd = " ".join([binary, "preview", "--width", "96", *args])
    r = subprocess.run(["script", "-qc", cmd, "/dev/null"], cwd=cwd, env=env, capture_output=True, text=True, check=True)
    lines = [ln.rstrip("\r") for ln in r.stdout.splitlines() if ln.strip("\r")]
    lines = [ln for ln in lines if not ln.startswith("Prompt preview")]
    return CLOCK.sub("08:15:00 PM", "\n".join(lines))


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    out = Path(argv[0]).resolve()
    binary = argv[argv.index("--bin") + 1] if "--bin" in argv else None
    with tempfile.TemporaryDirectory(prefix="mehshell-shot.") as t:
        if not binary:
            binary = os.path.join(t, "mehshell")
            subprocess.run(["go", "build", "-o", binary, "."], cwd=ROOT, check=True)
        home = os.path.join(t, "home")
        proj = os.path.join(home, "projects", "drift-atlas")
        os.makedirs(proj)
        Path(proj, "go.mod").write_text("module example.com/drift-atlas\n\ngo 1.25\n")
        git = ["git", "-c", "user.email=demo@example.com", "-c", "user.name=demo"]
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=proj, check=True)
        subprocess.run(git + ["add", "-A"], cwd=proj, check=True)
        subprocess.run(git + ["commit", "-qm", "first chart"], cwd=proj, check=True)
        blocks = []
        for label, args in [("lean", ["--style", "lean"]), ("classic", ["--style", "classic"]),
                            ("rainbow", ["--style", "rainbow"]), ("rainbow, after a failed command",
                                                                  ["--style", "rainbow", "--exit-code", "1"])]:
            text = preview(binary, home, proj, *args)
            blocks.append(f'<div class="label">{html.escape(label)}</div><pre>{to_html(text)}</pre>')
        page = Path(t, "shot.html")
        page.write_text(f"""<!doctype html><meta charset="utf-8"><style>
html,body{{margin:0;background:{BG}}}
body{{padding:28px 32px;font-family:"MesloLGS Nerd Font Mono","MesloLGM Nerd Font Mono",monospace;font-size:17px;color:{FG}}}
pre{{margin:0 0 22px;font:inherit;line-height:1.45;white-space:pre}}
.label{{font-family:system-ui,sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#7d8590;margin-bottom:6px}}
</style><body>{''.join(blocks)}</body>""")
        r = subprocess.run([sys.executable, str(HERE / "render_html.py"), str(page), str(out), "1180x470", "--scale", "2"])
        return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
