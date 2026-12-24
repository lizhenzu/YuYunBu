import glob, math, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
FD='C:/Users/USER/AppData/Local/Temp/claude/s/615232156109/scratchpad/repo/tools/yearbook2026/fonts/'
fs=sorted(glob.glob('th/**/*.jpg',recursive=True)); PH=None
for f in fs[::7]:
    im=ImageOps.exif_transpose(Image.open(f)).convert('RGB')
    if im.width>im.height*1.2: PH=im; break
PW,PHh=1280,720
def font(n,s): return ImageFont.truetype(FD+n,s)
def bg():
    y=np.linspace(0,1,PHh)[:,None,None]; a=np.array([14,22,38])*(1-y)+np.array([24,38,62])*y
    return Image.fromarray(np.broadcast_to(a,(PHh,PW,3)).astype(np.uint8))
MX=[160+i*(PW-320)/11 for i in range(12)]; TY=640; EVM=1  # 2월 마커
def timeline(d,dot=True):
    d.line([(160,TY),(PW-160,TY)],fill=(120,135,160),width=3)
    for i,x in enumerate(MX):
        d.line([(x,TY-8),(x,TY+8)],fill=(120,135,160),width=2); d.text((x,TY+34),f'{i+1}월',font=font('Pretendard-Medium.otf',22),fill=(159,176,201),anchor='mm')
    for i in (1,4,6,8,10,11): d.regular_polygon((MX[i],TY-26,7),4,rotation=0,fill=(255,138,91))
    x=MX[EVM]; 
    if dot:
        for r,a in ((26,40),(16,90)): d.ellipse([x-r,TY-r,x+r,TY+r],fill=(255,211,107))
        d.ellipse([x-9,TY-9,x+9,TY+9],fill=(255,244,214))
def card(w,rot=0,bord=6):
    h=int(w*PH.height/PH.width); p=PH.resize((w,h),Image.LANCZOS); c=Image.new('RGB',(w+2*bord,h+2*bord),(255,255,255)); c.paste(p,(bord,bord))
    c=c.convert('RGBA'); 
    if rot: c=c.rotate(rot,expand=True,resample=Image.BICUBIC)
    return c
def shadow(img,off=14,blur=18,op=150):
    a=img.split()[3].point(lambda v:v*op//255); sh=Image.new('RGBA',(img.width+80,img.height+80),(0,0,0,0)); sh.putalpha(Image.new('L',sh.size,0))
    m=Image.new('L',sh.size,0); m.paste(a,(40,40)); m=m.filter(ImageFilter.GaussianBlur(blur)); sh=Image.new('RGBA',sh.size,(0,0,0,255)); sh.putalpha(m); return sh
def put(base,img,cx,cy,sh=True):
    if sh: s=shadow(img); base.alpha_composite(s,(int(cx-s.width/2),int(cy-s.height/2+12)))
    base.alpha_composite(img,(int(cx-img.width/2),int(cy-img.height/2)))
def rings(base,cx,cy,rs,col=(255,226,160)):
    o=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for r,a,w in rs: d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=col+(a,),width=w)
    base.alpha_composite(o)
def streaks(base,x0,y0,x1,y1,n=7):
    o=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(o)
    for k in range(n):
        off=(k-n/2)*20; d.line([(x0+off*0.6,y0+off*0.3),(x1+off*0.6*0.2,y1+off*0.3*0.2)],fill=(255,226,160,70),width=4)
    base.alpha_composite(o.filter(ImageFilter.GaussianBlur(1.5)))
def label(base,cx,cy,t='겨울성경학교',size=34):
    d=ImageDraw.Draw(base); f=font('Pretendard-ExtraBold.otf',size); w=d.textlength(t,font=f)
    d.rounded_rectangle([cx-w/2-22,cy-26,cx+w/2+22,cy+26],radius=26,fill=(255,211,107)); d.text((cx,cy),t,font=f,fill=(30,30,40),anchor='mm')
def panel(kind,step):
    im=bg().convert('RGBA'); d=ImageDraw.Draw(im); timeline(d,True); x=MX[EVM]; fy=330  # 최종 중심
    if kind=='A':   # 위에서 쾅
        if step==0: c=card(300,-6); streaks(im,x,-20,x,170); put(im,c,x,150,False)
        if step==1: c=card(340); rings(im,x,fy+110,[(90,130,6),(170,70,4),(250,30,3)]); put(im,c,x,fy)
        if step==2: c=card(320); put(im,c,x,fy); label(im,x,fy+215)
    if kind=='B':   # 점에서 튀어나와 커지며 붙기
        if step==0: c=card(110); rings(im,x,TY,[(60,120,4),(110,60,3)]); put(im,c,x,520)
        if step==1: c=card(330); put(im,c,x,420); streaks(im,x,TY-20,x,520,5)
        if step==2: c=card(320); put(im,c,x,fy); label(im,x,fy+215); rings(im,x,fy,[(230,60,3)])
    if kind=='C':   # 옆에서 기울어져 날아와 철썩 + 핀
        if step==0: c=card(300,14); streaks(im,PW+60,200,x+260,300); put(im,c,x+330,260,False)
        if step==1: c=card(330,-3); rings(im,x,fy,[(220,90,5),(280,40,3)]); put(im,c,x+20,fy)
        if step==2:
            c=card(320,-3); put(im,c,x,fy); d=ImageDraw.Draw(im); d.ellipse([x-12,fy-c.height/2-6,x+12,fy-c.height/2+18],fill=(232,70,60)); label(im,x,fy+215)
    return im.convert('RGB')
caps={'A':'A. 위에서 쾅 — 사진이 위에서 빠르게 내려와 마커 위에 부딪히고 충격 링이 퍼짐',
'B':'B. 점에서 튀어나와 — 점에서 사진이 커지며 올라와 제자리에 붙음',
'C':'C. 옆에서 철썩 + 핀 — 기울어진 사진이 옆에서 날아와 핀으로 고정'}
steps=['① 날아오는 중','② 붙는 순간','③ 붙은 뒤']
for k in 'ABC':
    W=800; H=450; sheet=Image.new('RGB',(W*3+40,H+130),(8,12,22)); d=ImageDraw.Draw(sheet)
    d.text((20,34),caps[k],font=font('Pretendard-Bold.otf',34),fill=(255,211,107),anchor='lm')
    for i in range(3):
        p=panel(k,i).resize((W,H),Image.LANCZOS); sheet.paste(p,(i*(W+20),80)); d.text((i*(W+20)+10,80+H+22),steps[i],font=font('Pretendard-Medium.otf',26),fill=(200,210,230),anchor='lm')
    sheet.save(f'intro_mock_{k}.png')
print('ok')
