import numpy as np, subprocess, wave, math, sys
exec(open('../../../583978004363/scratchpad/ev_mock2.py',encoding='utf-8').read().split("def panel(k,s):")[0])
FPS=30; DUR=4.6; SR=44100
def sm(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def eo(x): x=min(1,max(0,x)); return 1-(1-x)**3
S=42
f_=font('Pretendard-ExtraBold.otf',S); d0_=ImageDraw.Draw(Image.new('RGBA',(4,4))); WS=[d0_.textlength(c,font=f_) for c in NAME]; _x=CX-sum(WS)/2; XS=[]
for w in WS: XS.append(_x+w/2); _x+=w
PILL=pill(NAME,S); TXC=tl(NAME,S,'Pretendard-ExtraBold.otf',OR)
LET=[tl(c,S,'Pretendard-ExtraBold.otf',(255,211,107)) for c in NAME]
T0=0.9
def frame(k,t):
    b=base.copy()
    if k=='A':
        u=(t-T0)/0.7
        if u>0:
            e=eo(u); x=1500+(CX-1500)*e
            if u<1: streak(b,x+60,x+260,CY,5)
            put(b,PILL,x,CY,sm(u/0.25)*0.95+0.05*(u>=1),1.0)
            r=(t-(T0+0.7))/0.8
            if 0<r<1: rings(b,CX,CY,[(int(120+180*eo(r)),int(26+46*eo(r)),int(110*(1-r)),3)])
    if k=='B':
        for i,(c,xx) in enumerate(zip(NAME,XS)):
            u=(t-(T0+0.18*i))/0.32
            if u>0:
                e=sm(u); put(b,LET[i],xx,CY,min(1,u*2.2),1.5-0.5*e)
        tu=(t-(T0+0.18*5+0.45))/0.5
        if tu>0:
            L=(XS[-1]+30-(XS[0]-30))*sm(tu); ImageDraw.Draw(b).line([(XS[0]-30,CY+34),(XS[0]-30+L,CY+34)],fill=(232,198,122),width=3)
    if k=='C':
        u=(t-T0)/0.75
        if u>0:
            e=u*u*(3-2*u) if u<1 else 1; e=min(1,max(0,u))**2   # 점점 빨리 내려와 찍힘
            sc_=2.4-1.4*e; put(b,TXC,CX,CY,0.3+0.7*e,sc_,5*(1-e))
            r=(t-(T0+0.75))/0.8
            if 0<r<1: rings(b,CX,CY,[(int(120+160*eo(r)),int(28+40*eo(r)),int(110*(1-r)),3)])
            l=sm((t-(T0+0.9))/0.7)
            if l>0:
                d=ImageDraw.Draw(b); d.line([(CX-180-120*l,CY),(CX-180,CY)],fill=(232,198,122),width=3); d.line([(CX+180,CY),(CX+180+120*l,CY)],fill=(232,198,122),width=3)
    return b.convert('RGB')
# ---- 효과음 ----
rng=np.random.default_rng(3)
def lp(x,fc): 
    from scipy.signal import lfilter; a=np.exp(-2*np.pi*fc/SR); return lfilter([1-a],[1,-a],x)
def env(n,a,r): t=np.arange(n)/SR; return np.minimum(1,t/a)*np.exp(-t/r)
def whoosh(d): n=int(d*SR); t=np.arange(n)/SR; x=lp(rng.standard_normal(n),900)*np.sin(np.pi*t/d)**1.5; return x*1.8
def tap(): n=int(0.25*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*180*t*np.exp(-t*8))*env(n,.002,.06)*0.9+lp(rng.standard_normal(n),3000)*env(n,.001,.02)*0.4
def tick(f): n=int(0.18*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*f*t)*env(n,.002,.05)*0.6
def ding(f=1320): n=int(1.2*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*f*2.01*t)+0.2*np.sin(2*np.pi*f*3.02*t))*env(n,.002,.35)*0.45
def thud(): n=int(0.7*SR); t=np.arange(n)/SR; return np.sin(2*np.pi*(55+90*np.exp(-t*18))*t)*env(n,.003,.22)*1.1+lp(rng.standard_normal(n),600)*env(n,.001,.05)*0.5
def sparkle(): 
    n=int(1.2*SR); x=np.zeros(n)
    for i in range(8):
        s=int(i*0.08*SR+rng.integers(0,2000)); f=rng.choice([1760,2093,2637,3136]); m=int(0.25*SR); t=np.arange(m)/SR
        x[s:s+m]+=(np.sin(2*np.pi*f*t)*env(m,.002,.08)*0.25)[:max(0,n-s)][:m] if s+m<=n else 0
    return x
def audio(k):
    buf=np.zeros(int(DUR*SR),np.float32)
    def add(sig,t,g=1.0):
        s=int(t*SR); e=min(len(buf),s+len(sig)); buf[s:e]+=(sig[:e-s]*g).astype(np.float32)
    if k=='A': add(whoosh(0.7),T0); add(tap(),T0+0.7)
    if k=='B':
        for i,f in enumerate([660,740,830,930,1040]): add(tick(f),T0+0.18*i+0.05)
        add(ding(),T0+0.18*5+0.45)
    if k=='C': add(thud(),T0+0.75); add(sparkle(),T0+0.85,0.8)
    buf=np.clip(buf*0.55,-1,1); return (buf*32767).astype(np.int16)
for k in 'ABC':
    out=f'ev_vid_{k}.mp4'
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1380x540','-r','30','-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',f'v_{k}.mp4'],stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)): p.stdin.write(np.array(frame(k,i/FPS)).tobytes())
    p.stdin.close(); p.wait()
    w=wave.open(f'a_{k}.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(audio(k).tobytes()); w.close()
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'v_{k}.mp4','-i',f'a_{k}.wav','-c:v','copy','-c:a','aac','-b:a','160k','-shortest',out])
print('ok')
