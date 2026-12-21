#!/bin/sh
set -eu

for tool in xdotool fluxbox x11vnc websockify scrot xclip; do
    command -v "$tool"
done
test -r /usr/share/novnc/vnc.html

scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
with-display fluxbox >"$scratch/fluxbox.log" 2>&1 &
for attempt in $(seq 1 40); do
    if with-display xprop -root _NET_SUPPORTING_WM_CHECK | grep -q 'window id #'; then
        break
    fi
    sleep 0.25
done
with-display xprop -root _NET_SUPPORTING_WM_CHECK | grep -q 'window id #'
with-display xdotool getdisplaygeometry
with-display scrot "$scratch/screenshot.png"
with-display python - "$scratch/screenshot.png" <<'PY'
import sys

import mss
import pyautogui
from PIL import Image

assert tuple(pyautogui.size()) == (1280, 800)
with mss.MSS() as capture:
    assert capture.grab(capture.monitors[1]).size == (1280, 800)
with Image.open(sys.argv[1]) as screenshot:
    assert screenshot.size == (1280, 800)
PY
