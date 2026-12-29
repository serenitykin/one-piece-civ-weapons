#!/bin/sh
# Rebuild everything: build first (stop if it fails), then all renders and the export check side by side.
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; cd "$(dirname "$0")/.." || exit 1
LOG=$("$B" -b --factory-startup --python-exit-code 1 -P source/build.py 2>&1); OK=$?
echo "$LOG" | grep -E "^R6|REPORT|Error|Traceback|line "; [ $OK -eq 0 ] || exit 1
for j in lineup close draw stance carry check; do "$B" -b --factory-startup ThreeSwordSet.blend --python-exit-code 1 -P source/render.py -- $j 2>&1 | grep -E "^PIVOT|^GLB|Error|Traceback|line " & done; wait
