#!/bin/bash
# v14 전체 렌더 + 조립:  bash render_v14.sh
C="$(cd "$(dirname "$0")" && pwd)"; O="$C/../out"; cd "$C/../data"
export YB_SCALE=2 YB_CRF=12 YB_PRESET=veryfast PYTHONPATH="$C" PYTHONIOENCODING=utf-8
python -X utf8 "$C/check_files.py" pick_v13.json|| true
N=$(python -X utf8 -c "import json;print(json.load(open(r'../out/meta.json',encoding='utf-8'))['total_frames'])")
K=5; S=$(( (N + K - 1) / K )); pids=()
for i in 1 2 3 4 5; do a=$(( (i-1)*S )); e=$(( i*S < N ? i*S : N )); python -X utf8 "$C/final_movie.py" "$O/main_$i.mp4" $a $e >"$O/main_$i.out" 2>"$O/main_$i.log" & pids+=($!); done
( env -u YB_CRF -u YB_PRESET python -X utf8 "$C/intro5.py" "$O/intro.mp4" >"$O/intro.out" 2>"$O/intro.log" ) & pids+=($!)
fail=0; for p in "${pids[@]}"; do wait $p || fail=1; done
if [ $fail != 0 ]; then echo RENDER FAILED; tail -n 5 "$O"/main_*.log "$O/intro.log"; exit 1; fi
echo rendered; unset YB_SCALE YB_CRF YB_PRESET
bash "$C/assemble.sh" concat
