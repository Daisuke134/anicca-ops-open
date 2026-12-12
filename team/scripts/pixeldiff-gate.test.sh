#!/bin/bash
# pixeldiff-gate tests (Issue #1279): verdict logic + real-PNG end-to-end.
# e2e needs pngjs/pixelmatch: NODE_PATH points at the local pixeldiff tool dir.
set -u; cd "$(dirname "$0")"; FAIL=0
check(){ node pixeldiff-gate.js --check-pct "$1" "$2" >/dev/null 2>&1; got=$?; if [ "$got" != "$3" ]; then echo "FAIL $1 $2: got $got want $3"; FAIL=1; else echo "ok $1 $2 -> $got"; fi }
check jp 2.4 0; check jp 1.7 1; check jp 3.1 1
check en 5.0 0; check en 2.0 0; check en 7.5 0; check en 1.9 1; check en 7.6 1
check honne 3.5 0; check honne 4.8 0; check honne 4.9 1
check xx 2.0 2
python3 -c "
from PIL import Image
Image.new('RGB',(100,100),(255,255,255)).save('/tmp/gate-a.png')
im=Image.new('RGB',(100,100),(255,255,255))
for x in range(2):
  for y in range(100): im.putpixel((x,y),(0,0,0))
im.save('/tmp/gate-b.png')"
NM="$HOME/workspace/tools/pixeldiff/node_modules"; [ -d "$NM" ] || NM="$(cd ../..; pwd)/tools/pixeldiff/node_modules"
NODE_PATH="$NM" node pixeldiff-gate.js jp /tmp/gate-a.png /tmp/gate-b.png e2e >/dev/null 2>&1; got=$?
if [ "$got" != "0" ]; then echo "FAIL e2e: got $got want 0"; FAIL=1; else echo "ok e2e jp 2.0% -> 0"; fi
exit $FAIL
