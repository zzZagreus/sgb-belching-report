#!/bin/bash
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
R="$HERE/render_scene.py"
for mode in '1.1_膈肌作用' '1.3_口呼吸' '2.1_SGB模式' '1.2_鼻呼吸'; do
  for start in 1 7 13 19 25 31 37 43 49 55 61 67; do
    end=$((start+5)); if [ "$end" -gt 72 ]; then end=72; fi
    /usr/local/bin/3dpy "$R" -- --mode "$mode" --start "$start" --end "$end"
  done
  /usr/local/bin/3dpy "$R" -- --mode "$mode" --start 73 --end 73
  python3 "$HERE/encode_animation.py" "$mode"
done
