import os
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
A=[a for a in g['ALB'] if '금요' in a['name']]; ids=[a['id'] for a in A]
print([ (a['id'],a['name']) for a in A]); print('album photos', sum(1 for p in g['P'] if p['album'] in ids))
