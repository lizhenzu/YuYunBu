import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD='C:/Users/USER/AppData/Local/Temp/claude/s/615232156109/scratchpad/repo/tools/yearbook2026/fonts/'
def font(n,s): return ImageFont.truetype(FD+n,s)
base=Image.open('ri2.png').convert('RGB').crop((60,70,520,250)).resize((1380,540),Image.LANCZOS)
a=np.array(base); a[385:455,770:1080]=a[385:455,440:750]; base=Image.fromarray(a).convert('RGBA')
CX,CY=918,420; NAME='겨울성경학교'; OR=(232,110,70)
def tl(t,size,fn,col):
    f=font(fn,size); d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); w=int(d0.textlength(t,font=f))+80; h=int(size*2)
    im=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(im).text((w/2,h/2),t,font=f,fill=col+(255,),anchor='mm'); return im
def put(b,lay,cx,cy,al=1.0,sc=1.0,blur=0):
    if sc!=1.0: lay=lay.resize((max(1,int(lay.width*sc)),max(1,int(lay.height*sc))),Image.LANCZOS)
    if blur: lay=lay.filter(ImageFilter.GaussianBlur(blur))
    if al<1: lay=lay.copy(); lay.putalpha(lay.split()[3].point(lambda v:int(v*al)))
    b.alpha_composite(lay,(int(cx-lay.width/2),int(cy-lay.height/2)))
def rings(b,cx,cy,rs):
    o=Image.new('RGBA',b.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for rx,ry,al,w in rs: d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(255,226,160,al),width=w)
    b.alpha_composite(o)
def streak(b,x0,x1,y,n=6):
    o=Image.new('RGBA',b.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for k in range(n): yy=y+(k-n/2)*9; d.line([(x0,yy),(x1,yy)],fill=(255,226,160,90),width=3)
    b.alpha_composite(o.filter(ImageFilter.GaussianBlur(1.2)))
def pill(t,size):
    d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); f=font('Pretendard-ExtraBold.otf',size); w=int(d0.textlength(t,font=f)); P=26
    im=Image.new('RGBA',(w+2*P+60,size*2),(0,0,0,0)); d=ImageDraw.Draw(im); cx=im.width/2; cy=im.height/2
    d.rounded_rectangle([cx-w/2-P,cy-size*0.75,cx+w/2+P,cy+size*0.75],radius=int(size*0.75),fill=(255,211,107)); d.text((cx,cy),t,font=f,fill=(30,30,40),anchor='mm'); return im
def panel(k,s):
    b=base.copy(); S=42
    if k=='A':
        L=pill(NAME,S)
        if s==0: streak(b,1150,1380,CY); put(b,L,1180,CY,0.85,1.0,1.5)
        if s==1: put(b,L,CX+8,CY,1.0,1.04); rings(b,CX,CY,[(230,52,110,3),(290,76,50,2)])
        if s==2: put(b,L,CX,CY)
    if k=='B':
        f=font('Pretendard-ExtraBold.otf',S); d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); ws=[d0.textlength(c,font=f) for c in NAME]; x=CX-sum(ws)/2; xs=[]
        for w in ws: xs.append(x+w/2); x+=w
        pop=[(1,1.0),(1.45,0.6),(0,0),(0,0),(0,0),(0,0)] if s==0 else [(1,1),(1,1),(1,1),(1.4,0.7),(1.8,0.35),(0,0)] if s==1 else [(1,1)]*6
        for c,xx,(sc_,al) in zip(NAME,xs,pop):
            if al>0: put(b,tl(c,S,'Pretendard-ExtraBold.otf',(255,211,107)),xx,CY,al,sc_)
        if s==2: ImageDraw.Draw(b).line([(xs[0]-30,CY+34),(xs[-1]+30,CY+34)],fill=(232,198,122),width=3)
    if k=='C':
        L=tl(NAME,S,'Pretendard-ExtraBold.otf',OR)
        if s==0: put(b,L,CX,CY,0.3,2.4,5)
        if s==1: put(b,L,CX,CY,1.0,1.12); rings(b,CX,CY,[(250,56,110,3),(320,84,50,2)])
        if s==2:
            put(b,L,CX,CY); d=ImageDraw.Draw(b); d.line([(CX-300,CY),(CX-180,CY)],fill=(232,198,122),width=3); d.line([(CX+180,CY),(CX+300,CY)],fill=(232,198,122),width=3)
    return b.convert('RGB')
caps={'A':('A. 한 덩어리가 옆에서 날아와 착 (금색 이름표)','효과음: 휙(날아옴) → 탁(착지)'),
'B':('B. 글자가 한 자씩 톡톡 커졌다가 제 크기로 나타남','효과음: 톡·톡·톡(글자마다) → 띵(마지막, 밑줄)'),
'C':('C. 큰 글자가 작아지며 도장처럼 쿵 찍힘 (주황색)','효과음: 쿵(도장) → 반짝(여운)')}
st=['① 날아오는 중','② 붙는 순간','③ 붙은 뒤']
for k in 'ABC':
    W,H=900,352; sheet=Image.new('RGB',(W,110+3*(H+44)),(8,12,22)); d=ImageDraw.Draw(sheet)
    d.text((20,34),caps[k][0],font=font('Pretendard-Bold.otf',32),fill=(255,211,107),anchor='lm'); d.text((20,76),caps[k][1],font=font('Pretendard-Medium.otf',24),fill=(200,210,230),anchor='lm')
    for i in range(3):
        y=110+i*(H+44); sheet.paste(panel(k,i).resize((W,H),Image.LANCZOS),(0,y)); d.text((12,y+H+22),st[i],font=font('Pretendard-Medium.otf',24),fill=(200,210,230),anchor='lm')
    sheet.save(f'ev2_{k}.png')
print('ok')
