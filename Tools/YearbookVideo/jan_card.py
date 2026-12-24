import numpy as np, cv2, subprocess, math, sys
from PIL import Image, ImageDraw, ImageFont
FONT='C:/Users/USER/AppData/Local/Temp/claude/s/615232156109/scratchpad/repo/tools/yearbook2026/fonts/'
S=2; W,H=960*S,540*S; FPS=30; DUR=5.5
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
top=np.array([14,22,38],np.float32); bot=np.array([24,38,62],np.float32)
BG=top+(bot-top)*(yy/H)[...,None]
BG=BG+(np.exp(-(((xx-W/2)/(W*.55))**2+((yy-H*.47)/(H*.5))**2))*14)[...,None]
BG=(BG*(1-0.32*(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)/2)[...,None]).astype(np.float32)
def txt(t,size,fn,col,track=0):
    f=ImageFont.truetype(FONT+fn,size*S); im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.text((W/2,H/2),t,font=f,fill=col+(255,),anchor='mm'); return np.array(im).astype(np.float32)/255
def sm(x): x=min(1,max(0,x)); return x*x*(3-2*x)
big=txt('1월',130,'Pretendard-ExtraBold.otf',(255,211,107))
sub=txt('새 마음으로',30,'Pretendard-Bold.otf',(255,255,255))
rs=np.random.RandomState(1); ys,xs=np.nonzero(big[...,3]>0.5); n=3500; j=rs.choice(len(xs),n,replace=False); tx=xs[j].astype(np.float32); ty=ys[j].astype(np.float32)-0.08*H
R=rs.rand(n).astype(np.float32); N=rs.randn(n).astype(np.float32); N2=rs.randn(n).astype(np.float32); DL=rs.rand(n).astype(np.float32)*0.6; PH=rs.rand(n).astype(np.float32)*6.28
sx=tx+N*30*S; sy=ty-(50+R*90)*S; PCOL=np.array([225,238,255],np.float32); GOLD=np.array([255,211,107],np.float32)
def dust(fr,t,a):
    e=np.clip((t-0.2-DL)/2.4,0,1); e=e*e*(3-2*e); sw=np.sin(np.pi*e)
    x=sx+(tx-sx)*e+14*S*sw*np.sin(PH+3*e); y=sy+(ty-sy)*e+14*S*sw*np.cos(PH+2*e)
    A=np.zeros((H,W),np.float32); C=np.zeros((H,W,3),np.float32)
    col=PCOL[None]*(1-e[:,None])+GOLD[None]*e[:,None]
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=x-x0; fy=y-y0
    for dx,dy,w in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
        xi=np.clip(x0+dx,0,W-1); yi=np.clip(y0+dy,0,H-1); np.add.at(A,(yi,xi),w)
        for c in range(3): np.add.at(C[...,c],(yi,xi),w*col[:,c])
    A=cv2.GaussianBlur(A,(0,0),1.3*S); C=cv2.GaussianBlur(C,(0,0),1.3*S)
    Cn=C/np.maximum(A[...,None],1e-4); Aa=np.clip(A*7,0,1)[...,None]*a*0.9
    fr[:]=fr*(1-Aa)+Cn*Aa
def put(fr,lay,dy,a):
    M=np.roll(lay,int(dy),axis=0); al=M[...,3:4]*a; fr[:]=fr*(1-al)+M[...,:3]*255*al
ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
for f in range(int(DUR*FPS)):
    t=f/FPS; fr=BG.copy()
    out=1-sm((t-4.7)/0.8)
    dust(fr,t,(1-sm((t-2.0)/1.0))*sm(t/0.6)*out)
    put(fr,big,-0.08*H,sm((t-1.8)/1.4)*out)                      # 큰 "1월" 천천히 나타남
    L=int(sm((t-2.4)/1.0)*60*S)                            # 금빛 줄이 가운데에서 양옆으로
    ln=sm((t-2.4)/1.0)*out
    if L>0:
        y=int(H*.5+0.085*H); ov=fr.copy(); cv2.line(ov,(W//2-L,y),(W//2+L,y),(232,198,122),S,cv2.LINE_AA); fr[:]=ov*ln+fr*(1-ln)
    put(fr,sub,0.135*H,sm((t-2.9)/1.0)*out)                # 한 줄 문구
    ff.stdin.write(np.clip(fr,0,255).astype(np.uint8).tobytes())
ff.stdin.close(); ff.wait()
