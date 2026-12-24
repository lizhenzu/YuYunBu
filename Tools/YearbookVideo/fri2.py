import os, collections
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
c=collections.Counter(); 
for s in g['SC']: c[(s['date'][:7],s.get('title'))]+=len(s['photos'])
print(sorted(c.items(), key=lambda kv: str(kv[0])))
