import sys,os,time
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
print('TOTAL',TOTAL,'TX0',round(TX0,1),file=sys.stderr)
for lbl,f0 in (('scene+trans',int(30*20)),('mid',int(30*120)),('mosaic',int((TX0-5)*30)),('ending',int((TX0+10)*30))):
    t0=time.time(); n=0
    for f in range(f0,f0+30): fr_at(f); n+=1
    print(lbl,round((time.time()-t0)/n,2),'s/frame',file=sys.stderr)
