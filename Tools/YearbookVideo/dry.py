import sys,os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'render4.py'),encoding='utf-8-sig').read().split("if __name__")[0]
g={'__file__':os.path.join(os.path.dirname(os.path.abspath(__file__)),'render4.py'),'__name__':'r4'}
exec(compile(src,'r4','exec'),g)
SC=g['SC']; from collections import Counter
print('scenes',Counter(s['layout'] for s in SC)); print('total body sec',round(g['TX0'],1),'photos',sum(len(s['photos']) for s in SC))
