#!/usr/bin/env python3
"""PreToolUse hook: before a push to main (main is what www.chinamap.app serves), run the screen check
(tools/ui_audit.js) when the push changes what visitors see; block if it finds a clipped, covered or
off-screen button, a page that scrolls sideways, or a page error.

Why a guard and not a rule: on 2026-12-05 the owner found, on their own iPhone, a first-visit note whose button sat under
the tab bar and pill-shaped rows he called unprofessional. "Look at the screenshots" was already a rule; it was not
enough. The first run of the check also found three more live faults nobody had seen. docs/DECISIONS.md 2026-12-05.

Only pushes that name main are checked (`git push origin main`, `HEAD:main`, `claude/x:main`): pushing a work branch
stays fast. A tree that passed is remembered (shots/ui-audit/.passed), so a second push of the same pages does not
run it again. Problems with the hook itself (no node, no Playwright, no git) exit 0 with a note: a broken guard must
not wedge the session. tests/test_claude_setup.py keeps it wired.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PUSH_MAIN = re.compile(r"(?:^|[;&|(]|\s)git(?:\s+-[cC]\s+\S+)*\s+push\b[^;&|]*?(?:\s|:)main(?:\s|$|[;&|)])")
UI = ["explorations/design-freeze/index.html", "tools/site", "tools/city_pages.py", "tools/build_site.py"]
TAIL_LINES = 30


def git(project, *args):
    return subprocess.run(["git", *args], cwd=project, capture_output=True, text=True, timeout=30)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if not PUSH_MAIN.search(command):
        return 0
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    try:
        git(project, "fetch", "-q", "origin", "main")
        changed = git(project, "diff", "--name-only", "origin/main", "HEAD", "--", *UI)
        if changed.returncode != 0:
            return 0
        if not changed.stdout.strip():
            return 0                                   # nothing a visitor sees changed
        tree = git(project, "rev-parse", *[f"HEAD:{p}" for p in UI]).stdout.split()
    except Exception:
        return 0
    stamp = project / "shots" / "ui-audit" / ".passed"
    key = " ".join(tree)
    if stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == key:
        return 0
    try:
        run = subprocess.run(["node", "tools/ui_audit.js"], cwd=project, capture_output=True, text=True, timeout=560)
    except FileNotFoundError:
        print("界面自检没跑：这台机器没有 node。上线前请手动跑 `node tools/ui_audit.js` 并看总览图。", file=sys.stderr)
        return 0
    except subprocess.TimeoutExpired:
        print("上线被拦下：界面自检跑了 9 分钟还没结束。先查清卡在哪一屏。", file=sys.stderr)
        return 2
    out = (run.stdout + run.stderr).strip().splitlines()
    if run.returncode == 0:
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(key, encoding="utf-8")
        return 0
    if run.returncode != 1:          # the check itself broke (no Playwright, the site did not build): say so, do not block
        print("界面自检自己出错了，没有结论：\n" + "\n".join(out[-TAIL_LINES:]), file=sys.stderr)
        return 0
    print("上线被拦下：界面自检发现手机或电脑上有按钮被裁掉、被盖住或页面能横着滑（下面列出）。"
          "修好再推；看总览图 shots/ui-audit/sheet.png，红框就是出问题的地方。\n\n" + "\n".join(out[-TAIL_LINES:]),
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
