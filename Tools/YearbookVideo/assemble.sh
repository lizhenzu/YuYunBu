#!/bin/bash
# 최종 조립 (Git Bash).  bash assemble.sh [concat]
#   concat : main_1~5.mp4 를 main.mp4 로 다시 이어붙임(화면을 새로 렌더했을 때만)
#   소리만 바꿀 때: build_audio.py 실행 후 bash assemble.sh
set -e
C="$(cd "$(dirname "$0")" && pwd)"; O="$C/../out"; D="$C/../data"
(cd "$D" && PYTHONPATH="$C" python -X utf8 "$C/build_audio.py")
python -X utf8 "$C/overlays.py" >/dev/null
cd "$O"
if [ "$1" = "concat" ]; then
  printf "file 'main_%d.mp4'\n" 1 2 3 4 5 > list.txt
  ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy main.mp4
fi
OFF=$(python -c "print(1318/30-0.6)")
TOT=$(python -X utf8 -c "import json;m=json.load(open('meta.json',encoding='utf-8'));print(m['total_frames']/30+1318/30-0.6)")
ST=$(python -c "print($TOT-5.6)")
FT=$(python -X utf8 -c "import json;print(json.load(open('meta.json',encoding='utf-8'))['foot_frame']/30+1318/30-0.6-0.001)")
TT=$(python -X utf8 -c "import json;m=json.load(open('meta.json',encoding='utf-8'));o=1318/30-0.6;print(''.join('*not(between(t,%.3f,%.3f))'%(o+a,o+b) for a,b in m['titles']))")
ffmpeg -y -loglevel error -i intro.mp4 -i main.mp4 -i mix.wav -loop 1 -i footer.png -loop 1 -i credit.png \
 -filter_complex "[0][1]xfade=transition=fade:duration=0.6:offset=$OFF[v];[v][3]overlay=0:0:shortest=0:enable='lt(t,$FT)$TT'[v2];[4]format=rgba,fade=t=in:st=$ST:d=0.6:alpha=1[c];[v2][c]overlay=0:0,format=yuv420p[vo]" \
 -map "[vo]" -map 2:a -c:v libx264 -crf 17 -preset slow -g 60 -c:a aac -b:a 192k -t $TOT -movflags +faststart -colorspace bt709 -color_primaries bt709 -color_trc bt709 "유년부_1년회고_5단계_v16_1080p.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "유년부_1년회고_5단계_v16_1080p.mp4"
