# 영상에 쓰는 사진이 모두 폴더에 있는지 검사:  python check_files.py  (data 폴더에서)
import os, sys, re, json
C = os.path.dirname(os.path.abspath(__file__)); ROOT = r'D:\Photo\2026_Temp_movie'
pick = json.load(open(os.path.join(C, '..', 'data', sys.argv[1]), encoding='utf-8'))
miss = [p for p in pick if not os.path.exists(p)]
names = {f for d, _, fs in os.walk(ROOT) if '최종' not in d for f in fs}
src = open(os.path.join(C, 'intro_options.py'), encoding='utf-8-sig').read(); a = src.index('MONTH_PICK = {'); intro = re.findall(r"'([^']+\.(?:jpe?g|png))'", src[a:src.index('}', a)])
miss += ['인트로 대표 ' + n for n in intro if n not in names]
src = open(os.path.join(C, 'group_finale.py'), encoding='utf-8').read(); a = src.index('SEQ = ['); seq = re.findall(r"'([^']+)'", src[a:src.index(']', a)])
miss += ['끝 단체 ' + n for n in seq if not os.path.exists(os.path.join(ROOT, '단체사진', n))]
if not any('PHOTO' in n for n in names): miss.append('모자이크 PHOTO')
print('검사: 본문', len(pick), '인트로', len(intro), '끝 단체', len(seq), '→ 없는 파일', len(miss)); [print('  없음', m) for m in miss]
