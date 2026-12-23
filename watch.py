"""Clawd plushie watcher.

Reads claude.dev's swag status file and sends a phone push through ntfy
when something changes, especially when the plushie becomes claimable.
"""
import json
import os
import pathlib
import sys
import urllib.request

STATUS_URL = "https://claude.dev/terminal/swag-status.json"
CLAIM_URL = "https://claude.dev/terminal"
STATE = pathlib.Path(os.environ.get("STATE_FILE", "state.json"))
TOPIC = os.environ["NTFY_TOPIC"]
NAMES = {"plushie": "毛绒", "stickers": "贴纸", "boo": "boo"}


def notify(title, message, priority=4, tags=None):
    body = {
        "topic": TOPIC,
        "title": title,
        "message": message,
        "priority": priority,
        "click": CLAIM_URL,
        "tags": tags or [],
    }
    req = urllib.request.Request(
        "https://ntfy.sh/",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if os.environ.get("DRY_RUN"):
        print("[dry run] would notify:", json.dumps(body, ensure_ascii=False))
        return
    with urllib.request.urlopen(req, timeout=20) as r:
        print("ntfy:", r.status)


def fetch_status():
    req = urllib.request.Request(
        STATUS_URL,
        headers={"User-Agent": "clawd-plushie-watch (personal, every 5 min)",
                 "Cache-Control": "no-cache"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def name(item):
    return NAMES.get(item, item)


def main():
    if os.environ.get("SEND_TEST") == "true":
        notify("测试：Clawd 监控", "能收到这条，说明推送配好了。", priority=3, tags=["test_tube"])
        return 0

    if os.environ.get("STATUS_JSON"):  # for local testing
        status = json.loads(os.environ["STATUS_JSON"])
    else:
        try:
            status = fetch_status()
        except Exception as e:  # network hiccup: stay quiet, try again next run
            print("fetch failed:", e)
            return 0

    # order inside a list doesn't matter, so sort lists before comparing
    if isinstance(status, dict):
        status = {k: sorted(v) if isinstance(v, list) else v for k, v in status.items()}
    prev = json.loads(STATE.read_text()) if STATE.exists() else None
    print("now:", json.dumps(status), "| before:", json.dumps(prev))
    if status == prev:
        return 0

    off_now = set(status.get("off", []))
    off_before = set(prev.get("off", [])) if prev else None

    if off_before is None:
        # first run: only shout if the plushie is already open
        if "plushie" not in off_now:
            notify("Clawd 毛绒好像能领了！",
                   "状态文件里毛绒不在关闭列表里。快去 claude.dev/terminal 输入 /plushies",
                   priority=5, tags=["rotating_light"])
    else:
        opened = off_before - off_now
        closed = off_now - off_before
        if "plushie" in opened:
            notify("Clawd 毛绒补货了！",
                   "快去 claude.dev/terminal 输入 /plushies，手快一点！",
                   priority=5, tags=["rotating_light"])
            opened.discard("plushie")
        if opened:
            items = "、".join(name(i) for i in sorted(opened))
            notify(f"claude.dev 有东西能领了：{items}",
                   f"打开 claude.dev/terminal 看看（{items} 从关闭列表里消失了）",
                   priority=4, tags=["gift"])
        if closed and not opened:
            items = "、".join(name(i) for i in sorted(closed))
            notify(f"claude.dev 状态变了：{items} 现在关着",
                   "这几样刚进了关闭列表（领完了，或者是新加的、还没开放的东西）。",
                   priority=2)
        if off_before == off_now:  # same lists, so some other field changed
            notify("claude.dev 周边状态有变化",
                   "状态文件变了，可能有新东西：" + json.dumps(status, ensure_ascii=False),
                   priority=3, tags=["eyes"])

    STATE.write_text(json.dumps(status, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
