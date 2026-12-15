import re, json, subprocess, os, concurrent.futures as cf
SITE='https://bit2001-001-site4.dtempurl.com'
get=lambda u: subprocess.run(['curl','-sS','-m','60',SITE+u],capture_output=True,text=True).stdout
albums=json.loads(re.search(r'const DATA = (\[.*?\]);',get('/Albums'),re.S).group(1))
for a in albums:
    a['photos']=[] if a['n']==0 else json.loads(re.search(r'let P = (\[.*?\]);',get(f"/Albums/Details/{a['id']}"),re.S).group(1))
json.dump(albums,open('albums.json','w'),ensure_ascii=False)
jobs=[]
for a in albums:
    for p in a['photos']:
        out=f"thumbs/{a['id']}_{p['id']}.jpg"
        if not os.path.exists(out): jobs.append((p['th'],out))
def dl(j): subprocess.run(['curl','-sS','-m','60','-o',j[1],SITE+j[0]])
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(dl,jobs))
print(len(albums),'albums',sum(len(a['photos']) for a in albums),'photos')
