import os
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
print('TX0',round(TX0,2),'TE_CUT',round(TE_CUT,3),'TOTAL',TOTAL,round(TOTAL/30,1),'video total',round(TOTAL/30+B0_,1))
