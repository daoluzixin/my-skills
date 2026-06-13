#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  browser_url.sh [--app APP]
EOF
}

app_name=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --app)
      app_name="$2"
      shift 2
      ;;
    *)
      usage >&2
      exit 1
      ;;
  esac
done

if [[ -z "$app_name" ]]; then
  app_name="$(osascript <<'APPLESCRIPT'
tell application "System Events"
  set frontApp to first application process whose frontmost is true
  return name of frontApp
end tell
APPLESCRIPT
)"
fi

BROWSER_URL_APP="$app_name" osascript <<'APPLESCRIPT'
on run
  set appName to system attribute "BROWSER_URL_APP"
  if appName is missing value or appName is "" then error "Unable to determine browser app"

  if appName is "Google Chrome" or appName is "Chromium" or appName is "Brave Browser" or appName is "Microsoft Edge" or appName is "Arc" then
    using terms from application "Google Chrome"
      tell application appName
        if (count of windows) is 0 then error appName & " has no window"
        set pageUrl to URL of active tab of front window
      end tell
    end using terms from
  else if appName is "Safari" then
    using terms from application "Safari"
      tell application "Safari"
        if (count of windows) is 0 then error "Safari has no window"
        set pageUrl to URL of current tab of front window
      end tell
    end using terms from
  else
    error "Unsupported browser app: " & appName
  end if

  return pageUrl
end run
APPLESCRIPT
