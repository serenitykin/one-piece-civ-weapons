#!/bin/sh
# Rebuild the flintlock: build (stop if it fails), then renders and export check side by side.
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; cd "$(dirname "$0")/.." || exit 1
LOG=$("$B" -b --factory-startup --python-exit-code 1 -P source/flintlock.py 2>&1); OK=$?
echo "$LOG" | grep -E "^REPORT|Error|Traceback|line "; [ $OK -eq 0 ] || exit 1
for j in "side,close,left" "scale,ready" "aim,ring" "fire,check"; do "$B" -b --factory-startup Flintlock.blend --python-exit-code 1 -P source/flintlock.py -- $j 2>&1 | grep -E "^GLB|Error|Traceback|line " & done; wait
rm -rf source/__pycache__ ../weapons/source/__pycache__
