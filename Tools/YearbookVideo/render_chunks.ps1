# 본문+마무리 병렬 렌더 (약 25~30분). 먼저 meta.py 를 돌려 총 프레임을 확인.
$b='D:\Photo\2026_Temp_movie\최종_5단계'
$env:YB_SCALE='2'; $env:YB_CRF='12'; $env:YB_PRESET='veryfast'; $env:PYTHONPATH="$b\code"; $env:PYTHONIOENCODING='utf-8'
Push-Location "$b\data"; python -X utf8 "$b\code\meta.py"; Pop-Location
$n=(Get-Content "$b\out\meta.json" -Raw -Encoding utf8 | ConvertFrom-Json).total_frames
$k=5; $s=[math]::Ceiling($n/$k)
for($i=1;$i -le $k;$i++){ $a=($i-1)*$s; $e=[math]::Min($n,$i*$s)
  Start-Process -WindowStyle Hidden -WorkingDirectory "$b\data" -FilePath python -ArgumentList '-X','utf8',"$b\code\final_movie.py","$b\out\main_$i.mp4",$a,$e -RedirectStandardError "$b\out\main_$i.log" -RedirectStandardOutput "$b\out\main_$i.out" }
"launched $n frames. out\main_*.log 마지막 줄로 진행 확인"
