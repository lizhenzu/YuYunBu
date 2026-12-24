import math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD='C:/Users/USER/AppData/Local/Temp/claude/s/615232156109/scratchpad/repo/tools/yearbook2026/fonts/'
PW,PH=1280,720
def font(n,s): return ImageFont.truetype(FD+n,s)
def bg():
    y=np.linspace(0,1,PH)[:,None,None]; a=np.array([14,22,38])*(1-y)+np.array([24,38,62])*y
    im=Image.fromarray(np.broadcast_to(a,(PH,PW,3)).astype(np.uint8)).convert('RGBA')
    # 중앙 은은한 빛
    g=Image.new('L',(PW,PH),0); ImageDraw.Draw(g).ellipse([340,120,940,520],fill=40); g=g.filter(ImageFilter.GaussianBlur(90))
    im.alpha_composite(Image.merge('RGBA',[Image.new('L',(PW,PH),v) for v in (255,230,170)]+[g])); return im
MX=[160+i*(PW-320)/11 for i in range(12)]; TY=655
def timeline(im):
    d=ImageDraw.Draw(im); d.line([(160,TY),(PW-160,TY)],fill=(120,135,160),width=3)
    for i,x in enumerate(MX): d.line([(x,TY-8),(x,TY+8)],fill=(120,135,160),width=2); d.text((x,TY+30),f'{i+1}월',font=font('Pretendard-Medium.otf',20),fill=(159,176,201),anchor='mm')
    x=MX[1]
    for r in (24,15): d.ellipse([x-r,TY-r,x+r,TY+r],fill=(255,211,107))
    d.ellipse([x-8,TY-8,x+8,TY+8],fill=(255,244,214))
def tl(t,size,fn,col):
    f=font(fn,size); d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); w=int(d0.textlength(t,font=f))+60; h=int(size*1.8)
    im=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(im).text((w/2,h/2),t,font=f,fill=col+(255,),anchor='mm'); return im
def put(base,lay,cx,cy,a=1.0,sc=1.0,blur=0):
    if sc!=1.0: lay=lay.resize((max(1,int(lay.width*sc)),max(1,int(lay.height*sc))),Image.LANCZOS)
    if blur: lay=lay.filter(ImageFilter.GaussianBlur(blur))
    if a<1: lay=lay.copy(); lay.putalpha(lay.split()[3].point(lambda v:int(v*a)))
    base.alpha_composite(lay,(int(cx-lay.width/2),int(cy-lay.height/2)))
def rings(base,cx,cy,rs):
    o=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for rx,ry,a,w in rs: d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(255,226,160,a),width=w)
    base.alpha_composite(o)
def streak(base,x0,x1,y,n=6):
    o=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for k in range(n): yy=y+(k-n/2)*14; d.line([(x0,yy),(x1,yy)],fill=(255,226,160,80),width=4)
    base.alpha_composite(o.filter(ImageFilter.GaussianBlur(1.5)))
NAME='겨울성경학교'; CY=420
def pill(t,size):
    d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); f=font('Pretendard-ExtraBold.otf',size); w=int(d0.textlength(t,font=f)); P=40
    im=Image.new('RGBA',(w+2*P+60,size*2),(0,0,0,0)); d=ImageDraw.Draw(im); cx=im.width/2; cy=im.height/2
    d.rounded_rectangle([cx-w/2-P,cy-size*0.8,cx+w/2+P,cy+size*0.8],radius=int(size*0.8),fill=(255,211,107)); d.text((cx,cy),t,font=f,fill=(30,30,40),anchor='mm'); return im
def panel(k,s):
    im=bg(); timeline(im); put(im,tl('2월',110,'Pretendard-ExtraBold.otf',(255,255,255)),640,290)
    d=ImageDraw.Draw(im); d.line([(580,352),(700,352)],fill=(170,150,100),width=3)
    if k=='A':
        L=pill(NAME,60)
        if s==0: streak(im,1000,1280,CY); put(im,L,1040,CY,0.8,1.0,2)
        if s==1: put(im,L,648,CY,1.0,1.04); rings(im,640,CY,[(300,70,110,4),(380,100,50,3)])
        if s==2: put(im,L,640,CY)
    if k=='B':
        f=font('Pretendard-ExtraBold.otf',74); d0=ImageDraw.Draw(Image.new('RGBA',(4,4))); ws=[d0.textlength(c,font=f) for c in NAME]; x=640-sum(ws)/2; xs=[]
        for w in ws: xs.append(x+w/2); x+=w
        pop=[(1,1.0),(1.45,0.6),(0,0),(0,0),(0,0),(0,0)] if s==0 else [(1,1),(1,1),(1,1),(1.4,0.7),(1.8,0.35),(0,0)] if s==1 else [(1,1)]*6
        for c,xx,(sc_,a) in zip(NAME,xs,pop):
            if a>0: put(im,tl(c,74,'Pretendard-ExtraBold.otf',(255,211,107)),xx,CY,a,sc_)
        if s==2: d=ImageDraw.Draw(im); d.line([(xs[0]-40,CY+58),(xs[-1]+40,CY+58)],fill=(232,198,122),width=4)
    if k=='C':
        L=tl(NAME,74,'Pretendard-ExtraBold.otf',(255,138,91))
        if s==0: put(im,L,640,CY,0.3,2.4,6)
        if s==1: put(im,L,640,CY,1.0,1.1); rings(im,640,CY,[(330,80,120,4),(430,120,50,3)])
        if s==2:
            put(im,L,640,CY); d=ImageDraw.Draw(im); d.line([(220,CY),(330,CY)],fill=(232,198,122),width=3); d.line([(950,CY),(1060,CY)],fill=(232,198,122),width=3)
    return im.convert('RGB')
caps={'A':('A. 한 덩어리가 옆에서 날아와 착 (금색 이름표)','효과음: 휙(날아옴) → 탁(착지)'),
'B':('B. 글자가 한 자씩 톡톡 커졌다가 제 크기로 나타남','효과음: 톡·톡·톡(글자마다) → 띵(마지막, 밑줄)'),
'C':('C. 큰 글자가 작아지며 도장처럼 쿵 찍힘 (주황색)','효과음: 쿵(도장) → 반짝(여운)')}
st=['① 날아오는 중','② 붙는 순간','③ 붙은 뒤']
for k in 'ABC':
    W,H=800,450; sheet=Image.new('RGB',(W*3+40,H+150),(8,12,22)); d=ImageDraw.Draw(sheet)
    d.text((20,34),caps[k][0],font=font('Pretendard-Bold.otf',34),fill=(255,211,107),anchor='lm'); d.text((20,72),caps[k][1],font=font('Pretendard-Medium.otf',26),fill=(200,210,230),anchor='lm')
    for i in range(3):
        p=panel(k,i).resize((W,H),Image.LANCZOS); sheet.paste(p,(i*(W+20),110)); d.text((i*(W+20)+10,110+H+22),st[i],font=font('Pretendard-Medium.otf',26),fill=(200,210,230),anchor='lm')
    sheet.save(f'ev_mock_{k}.png')
print('ok')
