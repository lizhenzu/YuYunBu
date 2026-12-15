# keep.json(확정 사진 목록)의 원본만 받는다. 2~4단계를 건너뛰고 싶을 때 사용.
# 준비: 01_fetch_albums_thumbs.py 로 albums.json 을 만든 뒤, keep_list_20261215.json 을 keep.json 으로 복사.
import json, os, subprocess
SITE = 'https://bit2001-001-site4.dtempurl.com'
albums = json.load(open('albums.json'))
meta = {f"{a['id']}_{p['id']}.jpg": p for a in albums for p in a['photos']}
os.makedirs('orig', exist_ok=True)
for r in json.load(open('keep.json')):
    out = 'orig/' + r['f']
    if not os.path.exists(out): subprocess.run(['curl', '-sS', '-m', '120', '-o', out, SITE + meta[r['f']]['full']])
    print(r['no'], r['f'], os.path.getsize(out))
