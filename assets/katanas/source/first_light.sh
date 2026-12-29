#!/bin/sh
# Rebuild First Light: build (stop if it fails), then renders and export check side by side.
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; cd "$(dirname "$0")/.." || exit 1
LOG=$("$B" -b --factory-startup --python-exit-code 1 -P source/first_light.py 2>&1); OK=$?
echo "$LOG" | grep -E "REPORT|Error|Traceback|line "; [ $OK -eq 0 ] || exit 1
for j in sheet close held carry draw check; do "$B" -b --factory-startup first_light/FirstLight.blend --python-exit-code 1 -P source/first_light.py -- $j 2>&1 | grep -E "^GLB|Error|Traceback|line " & done; wait
