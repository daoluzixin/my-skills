#!/usr/bin/env python3
import argparse
import json
import re
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Optional


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def optional_run(cmd):
    return subprocess.run(cmd, check=False, capture_output=True, text=True)


def slugify(value: str) -> str:
    slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", value).strip("-")
    return slug or "article"


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", "", value).casefold()


def fallback_title_from_body(body: str) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return "article"


def write_article(output_dir: Path, account: str, index: int, title: str, url: str, body: str):
    account_slug = slugify(account)
    title_slug = slugify(title)[:80]
    filename = f"{account_slug}-{index:02d}-{title_slug}.md"
    path = output_dir / filename
    content = (
        f"# {title}\n\n"
        f"- account: {account}\n"
        f"- url: {url}\n"
        f"- fetched_at: {datetime.now().isoformat(timespec='seconds')}\n\n"
        f"{body.strip()}\n"
    )
    path.write_text(content, encoding="utf-8")
    return path


def frontmost_browser_info():
    script = r'''
tell application "System Events"
  set appName to name of first application process whose frontmost is true
end tell

if appName is "Google Chrome" or appName is "Chromium" or appName is "Brave Browser" or appName is "Microsoft Edge" or appName is "Arc" then
  using terms from application "Google Chrome"
    tell application appName
      set pageTitle to title of active tab of front window
      set pageUrl to URL of active tab of front window
    end tell
  end using terms from
else if appName is "Safari" then
  using terms from application "Safari"
    tell application "Safari"
      set pageTitle to name of front document
      set pageUrl to URL of front document
    end tell
  end using terms from
else
  error "Unsupported browser app: " & appName
end if

return appName & linefeed & pageTitle & linefeed & pageUrl
'''
    result = run(["osascript", "-e", script])
    app_name, title, url = result.stdout.splitlines()[:3]
    return app_name.strip(), title.strip(), url.strip()


def copy_frontmost_page_text(app_name: str):
    shortcut_script = (
        'tell application "System Events"\n'
        f'  tell process "{app_name}"\n'
        '    set frontmost to true\n'
        '  end tell\n'
        '  keystroke "a" using command down\n'
        '  delay 0.15\n'
        '  keystroke "c" using command down\n'
        '  delay 0.25\n'
        'end tell\n'
    )
    run(["osascript", "-e", shortcut_script])
    return run(["pbpaste"]).stdout


def capture_with_agent_browser(url: str, session_name: str):
    agent_browser = shutil.which("agent-browser") or "/opt/homebrew/bin/agent-browser"
    prefix = [agent_browser, "--session", session_name]
    agent_result = optional_run(prefix + ["open", url])
    if agent_result.returncode != 0:
        return None

    run(prefix + ["wait", "--load", "networkidle"])
    return {
        "title": run(prefix + ["get", "title"]).stdout.strip(),
        "url": run(prefix + ["get", "url"]).stdout.strip(),
        "body": run(prefix + ["get", "text", "body"]).stdout,
        "mode": "agent-browser",
    }


def capture_from_frontmost_browser():
    time.sleep(0.3)
    app_name, title, url = frontmost_browser_info()
    return {
        "title": title,
        "url": url,
        "body": copy_frontmost_page_text(app_name),
        "mode": f"browser-copy:{app_name}",
        "browserApp": app_name,
    }


def capture_article(url: Optional[str], session_name: str, capture_mode: str, from_frontmost_browser: bool):
    browser_capture = capture_from_frontmost_browser() if from_frontmost_browser else None
    target_url = url or (browser_capture or {}).get("url")

    if capture_mode in {"auto", "agent-browser"} and target_url:
        agent_capture = capture_with_agent_browser(target_url, session_name)
        if agent_capture:
            return agent_capture
        if capture_mode == "agent-browser":
            raise RuntimeError(f"agent-browser failed to capture {target_url}")

    if browser_capture is None:
        browser_capture = capture_from_frontmost_browser()
    return browser_capture


def save_article(*, account: str, index: int, output_dir: Path, session_name: str, capture_mode: str, url: Optional[str] = None, from_frontmost_browser: bool = False):
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    capture = capture_article(url, session_name, capture_mode, from_frontmost_browser)
    title = capture["title"].strip() or fallback_title_from_body(capture["body"])
    final_url = capture["url"].strip()
    saved = write_article(output_dir, account, index, title, final_url, capture["body"])
    return {
        "account": account,
        "index": index,
        "title": title,
        "url": final_url,
        "path": str(saved),
        "mode": capture["mode"],
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description="Capture a WeChat article from a URL or the frontmost browser tab and save it as Markdown."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--url")
    source.add_argument("--from-frontmost-browser", action="store_true")
    parser.add_argument("--account", required=True)
    parser.add_argument("--index", required=True, type=int)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--session-name", default="wechat-helper")
    parser.add_argument(
        "--capture-mode",
        choices=["auto", "agent-browser", "browser-copy"],
        default="auto",
        help="Prefer agent-browser re-fetching, direct frontmost browser copy, or auto fallback.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    result = save_article(
        account=args.account,
        index=args.index,
        output_dir=Path(args.output_dir),
        session_name=args.session_name,
        capture_mode=args.capture_mode,
        url=args.url,
        from_frontmost_browser=args.from_frontmost_browser,
    )
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
