#!/usr/bin/env python3
import argparse
import json
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set

from save_wechat_article import frontmost_browser_info, normalize_text, save_article


SCRIPT_DIR = Path(__file__).resolve().parent
COMPUTER_USE_DIR = (SCRIPT_DIR / "../../computer-use/scripts").resolve()
BUILD_SCRIPT = SCRIPT_DIR / "build_macos_binaries.sh"
VISION_SOURCE = COMPUTER_USE_DIR / "vision_ocr.swift"
POINTER_SOURCE = COMPUTER_USE_DIR / "pointer_event.swift"
VISION_BIN = COMPUTER_USE_DIR / ".build/vision_ocr"
POINTER_BIN = COMPUTER_USE_DIR / ".build/pointer_event"
MAIN_WINDOW_CANDIDATES = ["微信", "Weixin"]
OFFICIAL_ACCOUNTS_LABELS = ["公众号", "Official Accounts"]
ACCOUNT_TAB_LABELS = ["公众号", "Account"]
SEARCH_FIELD_LABELS = ["搜索", "Search", "Search Account", "搜索网络内容"]
SEARCH_ICON_TEXTS = ["Q", "◎"]
MORE_LABELS = ["更多", "More"]


@dataclass
class WindowGeometry:
    name: str
    x: int
    y: int
    width: int
    height: int


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def optional_run(cmd):
    return subprocess.run(cmd, check=False, capture_output=True, text=True)


def resolve_runner(source: Path, binary: Path):
    if binary.exists() and binary.stat().st_mtime >= source.stat().st_mtime:
        return [str(binary)]
    return ["swift", str(source)]


def build_binaries():
    run(["bash", str(BUILD_SCRIPT)])


def activate_wechat():
    run(["open", "-a", "WeChat"])
    time.sleep(0.6)


def list_windows(app_name: str) -> List[WindowGeometry]:
    script = f'''
tell application "System Events"
  tell process "{app_name}"
    set outputLines to {{}}
    repeat with w in windows
      set wn to name of w
      set p to position of w
      set s to size of w
      set end of outputLines to wn & "|" & (item 1 of p) & "|" & (item 2 of p) & "|" & (item 1 of s) & "|" & (item 2 of s)
    end repeat
    set AppleScript's text item delimiters to linefeed
    set joinedLines to outputLines as text
    set AppleScript's text item delimiters to ""
    return joinedLines
  end tell
end tell
'''
    result = run(["osascript", "-e", script])
    windows = []
    for raw_line in result.stdout.splitlines():
        parts = raw_line.split("|")
        if len(parts) != 5:
            continue
        name, x, y, width, height = parts
        windows.append(WindowGeometry(name=name, x=int(x), y=int(y), width=int(width), height=int(height)))
    return windows


def get_window(app_name: str, window_name: str) -> Optional[WindowGeometry]:
    for window in list_windows(app_name):
        if window.name == window_name:
            return window
    return None


def resolve_window_name(app_name: str, candidates: List[str]) -> Optional[str]:
    for candidate in candidates:
        if get_window(app_name, candidate) is not None:
            return candidate
    return None


def raise_window(app_name: str, window_name: str) -> bool:
    script = f'''
tell application "System Events"
  tell process "{app_name}"
    perform action "AXRaise" of window "{window_name}"
  end tell
end tell
'''
    return optional_run(["osascript", "-e", script]).returncode == 0


def focus_window(app_name: str, window_name: str) -> bool:
    if raise_window(app_name, window_name):
        return True
    window = get_window(app_name, window_name)
    if window is None:
        return False
    click_point(window.x + (window.width / 2.0), window.y + 20)
    time.sleep(0.3)
    return True


def image_dimensions(image_path: Path):
    result = run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(image_path)])
    width = None
    height = None
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("pixelWidth:"):
            width = float(stripped.split(":", 1)[1].strip())
        elif stripped.startswith("pixelHeight:"):
            height = float(stripped.split(":", 1)[1].strip())
    if width is None or height is None:
        raise RuntimeError(f"Unable to read image dimensions for {image_path}")
    return width, height


def capture_window(geometry: WindowGeometry):
    fd, temp_name = tempfile.mkstemp(prefix="wechat-helper-", suffix=".png")
    os.close(fd)
    Path(temp_name).unlink(missing_ok=True)
    image_path = Path(temp_name)
    run([
        "screencapture",
        "-x",
        f"-R{geometry.x},{geometry.y},{geometry.width},{geometry.height}",
        str(image_path),
    ])
    return image_path


def ocr_items(image_path: Path):
    cmd = resolve_runner(VISION_SOURCE, VISION_BIN)
    result = run(cmd + ["--image", str(image_path), "--pretty"])
    return json.loads(result.stdout)


def click_point(x: float, y: float):
    cmd = resolve_runner(POINTER_SOURCE, POINTER_BIN)
    run(cmd + ["--action", "click", "--x", str(x), "--y", str(y)])


def scroll_point(x: float, y: float, delta_y: int):
    cmd = resolve_runner(POINTER_SOURCE, POINTER_BIN)
    run(cmd + ["--action", "scroll", "--x", str(x), "--y", str(y), "--delta-y", str(delta_y)])


def item_to_screen(geometry: WindowGeometry, image_path: Path, item: dict):
    pixel_width, pixel_height = image_dimensions(image_path)
    scale_x = pixel_width / float(geometry.width)
    scale_y = pixel_height / float(geometry.height)
    x = geometry.x + float(item["centerX"]) / scale_x
    y = geometry.y + float(item["centerY"]) / scale_y
    return x, y, pixel_width, pixel_height


def capture_window_context(window: WindowGeometry):
    image_path = capture_window(window)
    items = ocr_items(image_path)
    pixel_width, pixel_height = image_dimensions(image_path)
    return image_path, items, pixel_width, pixel_height


def focus_search_input(window: WindowGeometry):
    image_path, items, pixel_width, pixel_height = capture_window_context(window)
    try:
        search_field = choose_any_text_item(
            items,
            SEARCH_FIELD_LABELS,
            min_y=0,
            max_y=pixel_height * 0.18,
            max_x=pixel_width * 0.45,
        )
        if search_field is None:
            raise RuntimeError(f"Unable to find the search field in window {window.name}")
        x, y, _, _ = item_to_screen(window, image_path, search_field)
        click_point(x, y)
    finally:
        image_path.unlink(missing_ok=True)
    time.sleep(0.1)


def paste_text(text: str, submit: bool = False):
    script = f'''
set the clipboard to "{text}"
tell application "System Events"
  keystroke "a" using command down
  delay 0.08
  keystroke "v" using command down
  delay 0.18
  if {str(submit).lower()} then
    key code 36
  end if
end tell
'''
    run(["osascript", "-e", script])


def browser_is_frontmost():
    script = r'''
tell application "System Events"
  set appName to name of first application process whose frontmost is true
end tell
return appName
'''
    app_name = run(["osascript", "-e", script]).stdout.strip()
    return app_name in {"Google Chrome", "Chromium", "Brave Browser", "Microsoft Edge", "Arc", "Safari"}


def wait_for_browser(timeout_seconds: float = 8.0):
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if browser_is_frontmost():
            return True
        time.sleep(0.2)
    return False


def wait_for_article_identity(timeout_seconds: float = 10.0, stable_rounds: int = 2):
    deadline = time.time() + timeout_seconds
    previous = None
    stable_count = 0
    rejected_titles = {
        normalize_text("Weixin Official Accounts Platform"),
        normalize_text("微信公众平台"),
    }

    while time.time() < deadline:
        try:
            _, title, url = frontmost_browser_info()
        except Exception:
            time.sleep(0.3)
            continue

        normalized_title = normalize_text(title)
        if not url.startswith("http"):
            time.sleep(0.3)
            continue
        if not normalized_title or normalized_title in rejected_titles or len(normalized_title) <= 4:
            time.sleep(0.3)
            continue

        current = (title.strip(), url.strip())
        if current == previous:
            stable_count += 1
        else:
            previous = current
            stable_count = 1

        if stable_count >= stable_rounds:
            return {
                "title": current[0],
                "url": current[1],
            }
        time.sleep(0.35)

    raise RuntimeError("Timed out waiting for a stable article title and URL")


def open_article_at(x: float, y: float):
    click_point(x, y)
    if wait_for_browser(timeout_seconds=2.5):
        return
    click_point(x, y)
    if wait_for_browser(timeout_seconds=8.0):
        return
    raise RuntimeError("Timed out waiting for a browser article window to open")


def choose_text_item(items: List[dict], text: str, *, min_y: float = 0.0, max_y: Optional[float] = None, min_x: Optional[float] = None, max_x: Optional[float] = None):
    target = normalize_text(text)
    candidates = []
    for item in items:
        normalized = normalize_text(item["text"])
        if target not in normalized and normalized not in target:
            continue
        if float(item["centerY"]) < min_y:
            continue
        if max_y is not None and float(item["centerY"]) > max_y:
            continue
        if min_x is not None and float(item["centerX"]) < min_x:
            continue
        if max_x is not None and float(item["centerX"]) > max_x:
            continue
        candidates.append(item)
    if not candidates:
        return None
    candidates.sort(key=lambda item: (float(item["centerY"]), float(item["centerX"])))
    return candidates[0]


def choose_any_text_item(items: List[dict], texts: List[str], *, min_y: float = 0.0, max_y: Optional[float] = None, min_x: Optional[float] = None, max_x: Optional[float] = None):
    for text in texts:
        item = choose_text_item(items, text, min_y=min_y, max_y=max_y, min_x=min_x, max_x=max_x)
        if item is not None:
            return item
    return None


def click_search_icon(window: WindowGeometry, title_labels: List[str]):
    image_path, items, pixel_width, pixel_height = capture_window_context(window)
    try:
        search_icon = choose_any_text_item(
            items,
            SEARCH_ICON_TEXTS,
            min_y=0,
            max_y=pixel_height * 0.22,
            min_x=pixel_width * 0.68,
        )
        if search_icon is not None:
            x, y, _, _ = item_to_screen(window, image_path, search_icon)
            click_point(x, y)
            return

        more_item = choose_any_text_item(
            items,
            MORE_LABELS,
            min_y=0,
            max_y=pixel_height * 0.30,
            min_x=pixel_width * 0.78,
        )
        if more_item is not None:
            scale_x = pixel_width / float(window.width)
            scale_y = pixel_height / float(window.height)
            target_x = window.x + (float(more_item["left"]) / scale_x) - min(window.width * 0.09, 70)
            target_y = window.y + (float(more_item["centerY"]) / scale_y)
            click_point(target_x, target_y)
            return

        title_item = choose_any_text_item(items, title_labels, min_y=0, max_y=pixel_height * 0.20)
        if title_item is not None:
            scale_y = pixel_height / float(window.height)
            target_x = window.x + window.width * 0.86
            target_y = window.y + (float(title_item["centerY"]) / scale_y)
            click_point(target_x, target_y)
            return

        raise RuntimeError(f"Unable to locate a search trigger in window {window.name}")
    finally:
        image_path.unlink(missing_ok=True)

def click_item_text(window: WindowGeometry, labels: List[str], *, min_y: float = 0.0, max_y: Optional[float] = None, min_x: Optional[float] = None, max_x: Optional[float] = None):
    image_path, items, _, pixel_height = capture_window_context(window)
    try:
        item = choose_any_text_item(items, labels, min_y=min_y, max_y=max_y or pixel_height, min_x=min_x, max_x=max_x)
        if item is None:
            raise RuntimeError(f"Unable to locate any of {labels} in window {window.name}")
        x, y, _, _ = item_to_screen(window, image_path, item)
        click_point(x, y)
    finally:
        image_path.unlink(missing_ok=True)


def window_contains_text(app_name: str, window_name: str, labels: List[str], *, min_y_ratio: float = 0.0, max_y_ratio: float = 1.0):
    window = get_window(app_name, window_name)
    if window is None:
        return False
    image_path, items, _, pixel_height = capture_window_context(window)
    try:
        return choose_any_text_item(
            items,
            labels,
            min_y=pixel_height * min_y_ratio,
            max_y=pixel_height * max_y_ratio,
        ) is not None
    finally:
        image_path.unlink(missing_ok=True)


def wait_for_account_popup(app_name: str, account: str, popup_window_name: str, timeout_seconds: float = 3.0):
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        exact_popup = get_window(app_name, account)
        if exact_popup is not None:
            return exact_popup

        generic_popup = get_window(app_name, popup_window_name)
        if generic_popup is not None and window_contains_text(
            app_name,
            popup_window_name,
            [account],
            min_y_ratio=0.0,
            max_y_ratio=0.35,
        ):
            return generic_popup
        time.sleep(0.25)
    return None


def open_account_from_main_search(app_name: str, account: str, popup_window_name: str):
    main_window_name = resolve_window_name(app_name, MAIN_WINDOW_CANDIDATES)
    if main_window_name is None:
        return None

    main_window = get_window(app_name, main_window_name)
    if main_window is None:
        return None

    focus_window(app_name, main_window_name)
    time.sleep(0.3)
    focus_search_input(main_window)
    paste_text(account, submit=True)
    time.sleep(0.8)

    popup = wait_for_account_popup(app_name, account, popup_window_name, timeout_seconds=1.8)
    if popup is not None:
        return popup

    main_window = get_window(app_name, main_window_name)
    if main_window is None:
        return None

    refreshed_image = capture_window(main_window)
    try:
        items = ocr_items(refreshed_image)
        item = choose_text_item(items, account, min_y=180)
        if item is None:
            return None
        x, y, _, _ = item_to_screen(main_window, refreshed_image, item)
        click_point(x, y)
    finally:
        refreshed_image.unlink(missing_ok=True)

    time.sleep(1.0)
    return wait_for_account_popup(app_name, account, popup_window_name, timeout_seconds=2.5)


def open_official_accounts_from_main(app_name: str, main_window_name: str, popup_window_name: str, search_window_name: str):
    main_window = get_window(app_name, main_window_name)
    if main_window is None:
        return False

    focus_window(app_name, main_window_name)
    time.sleep(0.3)
    try:
        click_item_text(main_window, OFFICIAL_ACCOUNTS_LABELS, min_y=200)
    except RuntimeError:
        return False

    time.sleep(1.0)
    if get_window(app_name, popup_window_name) or get_window(app_name, search_window_name):
        return True
    return open_search_from_main_official_accounts(app_name, main_window_name, popup_window_name, search_window_name)


def open_search_from_main_official_accounts(app_name: str, main_window_name: str, popup_window_name: str, search_window_name: str):
    main_window = get_window(app_name, main_window_name)
    if main_window is None:
        return False

    focus_window(app_name, main_window_name)
    time.sleep(0.3)
    image_path, items, _, pixel_height = capture_window_context(main_window)
    try:
        official_accounts_title = choose_any_text_item(items, OFFICIAL_ACCOUNTS_LABELS, min_y=0, max_y=pixel_height * 0.20)
        if official_accounts_title is None:
            return False
    finally:
        image_path.unlink(missing_ok=True)

    click_search_icon(main_window, OFFICIAL_ACCOUNTS_LABELS)
    time.sleep(0.8)
    if get_window(app_name, popup_window_name) or get_window(app_name, search_window_name):
        return True
    return False


def ensure_search_window(app_name: str, search_window_name: str, popup_window_name: str):
    activate_wechat()
    main_window_name = resolve_window_name(app_name, MAIN_WINDOW_CANDIDATES)
    if focus_window(app_name, search_window_name):
        time.sleep(0.4)
        return get_window(app_name, search_window_name)

    popup = get_window(app_name, popup_window_name)
    if popup is None:
        if main_window_name is not None:
            opened_search = open_search_from_main_official_accounts(app_name, main_window_name, popup_window_name, search_window_name)
        else:
            opened_search = False
        if opened_search:
            if focus_window(app_name, search_window_name):
                time.sleep(0.4)
                return get_window(app_name, search_window_name)
            popup = get_window(app_name, popup_window_name)

    if popup is None:
        if main_window_name is not None:
            opened = open_official_accounts_from_main(app_name, main_window_name, popup_window_name, search_window_name)
        else:
            opened = False
        if opened:
            if focus_window(app_name, search_window_name):
                time.sleep(0.4)
                return get_window(app_name, search_window_name)
            if popup is None:
                popup = get_window(app_name, popup_window_name)
            popup = get_window(app_name, popup_window_name)
        if popup is None:
            raise RuntimeError(
                "Unable to find the WeChat search window or an open official account popup. "
                "Could not open Official Accounts from the main WeChat window."
            )

    focus_window(app_name, popup_window_name)
    click_search_icon(popup, OFFICIAL_ACCOUNTS_LABELS)
    time.sleep(0.8)
    if not focus_window(app_name, search_window_name):
        raise RuntimeError("WeChat search window did not appear after clicking the popup search icon")
    time.sleep(0.4)
    window = get_window(app_name, search_window_name)
    if window is None:
        raise RuntimeError("Failed to read WeChat search window geometry")
    return window


def open_account_from_search(app_name: str, account: str, search_window_name: str, popup_window_name: str):
    popup = open_account_from_main_search(app_name, account, popup_window_name)
    if popup is not None:
        return popup

    search_window = ensure_search_window(app_name, search_window_name, popup_window_name)
    image_path = capture_window(search_window)
    try:
        items = ocr_items(image_path)
        account_tab = choose_any_text_item(items, ACCOUNT_TAB_LABELS, min_y=120, max_y=320)
        if account_tab is not None:
            x, y, _, _ = item_to_screen(search_window, image_path, account_tab)
            click_point(x, y)
            time.sleep(0.3)
    finally:
        image_path.unlink(missing_ok=True)

    focus_search_input(search_window)
    paste_text(account, submit=True)
    time.sleep(1.0)

    refreshed_image = capture_window(search_window)
    try:
        items = ocr_items(refreshed_image)
        item = choose_text_item(items, account, min_y=350, max_x=900)
        if item is None:
            raise RuntimeError(f"Unable to locate account result for {account}")
        x, y, _, _ = item_to_screen(search_window, refreshed_image, item)
        click_point(x, y)
    finally:
        refreshed_image.unlink(missing_ok=True)

    time.sleep(1.2)
    popup = wait_for_account_popup(app_name, account, popup_window_name, timeout_seconds=2.5)
    if popup is None:
        raise RuntimeError(f"WeChat popup window for account {account} did not appear")
    return popup


def is_metric_line(text: str):
    return any(marker in text for marker in ["阅读", "赞", "朋友", "转发", "看过", "付费"])


def is_time_marker_line(text: str):
    stripped = text.strip()
    return (
        bool(re.match(r"^(今天|昨天|前天)\s+\d{1,2}:\d{2}$", stripped))
        or bool(re.match(r"^\d+\s*分钟前$", stripped))
        or bool(re.match(r"^\d+\s*小时前$", stripped))
        or bool(re.match(r"^\d+\s*天前$", stripped))
    )


def is_non_title_line(text: str, account: str):
    static_labels = [
        "公众号",
        "已关注",
        "发消息",
        "全部",
        "贴图",
        "文章",
        "视频号",
        "置顶",
        "展开",
        "原创内容",
        "朋友关注",
        "视频号：",
        "搜索",
        "商务合作",
        "文章合作",
        "关于我们",
    ]
    if text == account:
        return True
    return any(label in text for label in static_labels)


def looks_like_title(text: str):
    stripped = text.strip()
    if len(stripped) < 5:
        return False
    return bool(re.search(r"[\u4e00-\u9fffA-Za-z0-9]", stripped))


def is_recent_section_label(text: str):
    stripped = text.strip()
    if stripped in {"今天", "昨天", "前天"}:
        return True
    if re.match(r"^\d{1,2}月\d{1,2}日$", stripped):
        return True
    if re.match(r"^\d{4}[/-]\d{1,2}[/-]\d{1,2}$", stripped):
        return True
    return False


def parse_recent_titles(items: List[dict], account: str, image_width: float, image_height: float):
    ordered = sorted(items, key=lambda item: (float(item["centerY"]), float(item["centerX"])))
    titles = []
    current_lines = []
    current_key = None
    has_recent_sections = any(is_recent_section_label(item["text"].strip()) for item in ordered)
    in_recent_section = not has_recent_sections
    fallback_min_y = image_height * 0.12
    fallback_min_left = image_width * 0.18

    def finalize_current():
        nonlocal current_lines, current_key
        if not current_lines:
            return
        title = "".join(line["text"].strip() for line in current_lines)
        left = min(float(line["left"]) for line in current_lines)
        top = min(float(line["top"]) for line in current_lines)
        right = max(float(line["left"]) + float(line["width"]) for line in current_lines)
        bottom = max(float(line["top"]) + float(line["height"]) for line in current_lines)
        click_target = {
            "left": left,
            "top": top,
            "width": max(1.0, min(image_width * 0.22, 220.0)),
            "height": max(1.0, bottom - top),
            "centerX": min(max(left + min(image_width * 0.18, 180.0), left + 40.0), image_width * 0.60),
            "centerY": top + ((bottom - top) / 2.0),
        }
        if title and not any(existing["key"] == current_key for existing in titles):
            titles.append({
                "title": title,
                "anchor": click_target,
                "key": current_key,
                "lines": current_lines[:],
                "titleBounds": {
                    "left": left,
                    "top": top,
                    "right": right,
                    "bottom": bottom,
                },
            })
        current_lines = []
        current_key = None

    for item in ordered:
        text = item["text"].strip()
        left = float(item["left"])
        center_y = float(item["centerY"])

        if is_recent_section_label(text):
            finalize_current()
            in_recent_section = True
            continue

        if not in_recent_section:
            continue

        if not has_recent_sections:
            if center_y < fallback_min_y or left < fallback_min_left:
                continue

        if left > image_width * 0.65:
            continue

        if is_metric_line(text) or is_time_marker_line(text):
            finalize_current()
            continue

        if is_non_title_line(text, account):
            continue

        if not looks_like_title(text):
            continue

        if current_lines and abs(center_y - float(current_lines[-1]["centerY"])) > 80:
            finalize_current()

        current_lines.append(item)
        current_key = normalize_text("".join(line["text"] for line in current_lines))

    finalize_current()
    return titles


def candidate_signature(candidate: dict):
    bounds = candidate.get("titleBounds", {})
    top = round(float(bounds.get("top", 0.0)) / 12.0)
    bottom = round(float(bounds.get("bottom", 0.0)) / 12.0)
    left = round(float(bounds.get("left", 0.0)) / 12.0)
    return f"{top}:{bottom}:{left}"


def next_article_candidate(
    app_name: str,
    popup_window_name: str,
    account: str,
    seen_candidate_keys: Set[str],
    seen_candidate_signatures: Set[str],
    scroll_attempt: int,
):
    popup = get_window(app_name, popup_window_name)
    if popup is None:
        raise RuntimeError("Account popup window is not available")

    focus_window(app_name, popup_window_name)
    time.sleep(0.3)
    image_path = capture_window(popup)
    try:
        items = ocr_items(image_path)
        _, _, pixel_width, pixel_height = item_to_screen(popup, image_path, {"centerX": 0, "centerY": 0})
        titles = parse_recent_titles(items, account, pixel_width, pixel_height)
        for title in titles:
            signature = candidate_signature(title)
            if title["key"] not in seen_candidate_keys and signature not in seen_candidate_signatures:
                return popup, image_path, title
    except Exception:
        image_path.unlink(missing_ok=True)
        raise

    image_path.unlink(missing_ok=True)
    if scroll_attempt <= 0:
        return None, None, None

    scroll_point(popup.x + popup.width * 0.55, popup.y + popup.height * 0.70, -650)
    time.sleep(0.6)
    return None, None, None


def fetch_account_articles(*, app_name: str, account: str, count: int, output_dir: Path, session_name: str, capture_mode: str, popup_window_name: str):
    results = []
    seen_candidate_keys: Set[str] = set()
    seen_candidate_signatures: Set[str] = set()
    seen_urls: Set[str] = set()
    scroll_attempts = 6

    while len(results) < count:
        popup, image_path, candidate = next_article_candidate(
            app_name,
            popup_window_name,
            account,
            seen_candidate_keys,
            seen_candidate_signatures,
            scroll_attempts,
        )
        if candidate is None:
            scroll_attempts -= 1
            if scroll_attempts < 0:
                raise RuntimeError(f"Unable to find {count} unique recent articles for {account}")
            continue

        try:
            x, y, _, _ = item_to_screen(popup, image_path, candidate["anchor"])
            seen_candidate_keys.add(candidate["key"])
            seen_candidate_signatures.add(candidate_signature(candidate))
            open_article_at(x, y)
        finally:
            image_path.unlink(missing_ok=True)

        identity = wait_for_article_identity()
        if identity["url"] in seen_urls:
            activate_wechat()
            focus_window(app_name, popup_window_name)
            time.sleep(0.4)
            continue

        result = save_article(
            account=account,
            index=len(results) + 1,
            output_dir=output_dir,
            session_name=session_name,
            capture_mode=capture_mode,
            url=identity["url"],
            from_frontmost_browser=(capture_mode == "browser-copy"),
        )
        results.append(result)
        seen_urls.add(identity["url"])
        scroll_attempts = 6

        activate_wechat()
        focus_window(app_name, popup_window_name)
        time.sleep(0.4)

    return results


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fetch the latest WeChat official account articles from the desktop client into Markdown files."
    )
    parser.add_argument("--accounts", required=True, help="Comma-separated official account names, for example: 量子位,机器之心,新智元")
    parser.add_argument("--count", type=int, default=3, help="How many latest recent articles to save per account")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--session-name", default="wechat-helper")
    parser.add_argument("--capture-mode", choices=["auto", "agent-browser", "browser-copy"], default="browser-copy")
    parser.add_argument("--app", default="WeChat")
    parser.add_argument("--search-window-name", default="WeChat (Window)")
    parser.add_argument("--popup-window-name", default="公众号")
    return parser.parse_args()


def main():
    args = parse_args()
    build_binaries()

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    accounts = [account.strip() for account in args.accounts.split(",") if account.strip()]
    if not accounts:
        raise RuntimeError("No valid account names were provided")

    all_results = []
    for account in accounts:
        popup = open_account_from_search(args.app, account, args.search_window_name, args.popup_window_name)
        account_results = fetch_account_articles(
            app_name=args.app,
            account=account,
            count=args.count,
            output_dir=output_dir,
            session_name=args.session_name,
            capture_mode=args.capture_mode,
            popup_window_name=popup.name,
        )
        all_results.append({
            "account": account,
            "articles": account_results,
        })

    print(json.dumps(all_results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
