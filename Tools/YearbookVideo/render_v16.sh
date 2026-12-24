#!/bin/bash
# v16: 바뀐 화면은 모자이크뿐이므로 마지막 조각(main_5)만 다시 렌더하고 조립
C="$(cd "$(dirname "$0")" && pwd)"; O="$C/../out"; cd "$C/../data"
export PYTHONPATH="$C" PYTHONIOENCODING=utf-8
python -X utf8 "$C/check_files.py" pick_v13.json || true
N=$(python -X utf8 -c "import json;print(json.load(open(r'../out/meta.json',encoding='utf-8'))['total_frames'])")
S=$(( (N + 4) / 5 ))
YB_SCALE=2 YB_CRF=12 YB_PRESET=veryfast python -X utf8 "$C/final_movie.py" "$O/main_5.mp4" $(( 4*S )) $N >"$O/main_5.out" 2>"$O/main_5.log" || { echo RENDER FAILED; tail -n 8 "$O/main_5.log"; exit 1; }
echo rendered
bash "$C/assemble.sh" concat
