#!/bin/bash
# shots.sh OUT.png COLS name... : contact sheet of work/ui/shots/<name>.png
cd "$(dirname "$0")/../../work/ui/shots"; o=$1; c=$2; shift 2
python ../../../tools/sheet.py "../../source/$o" "$c" 480 360 "${@/%/.png}"
