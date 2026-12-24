import numpy as np, subprocess, wave
src=open('../../../583978004363/scratchpad/ev_vid.py',encoding='utf-8').read()
exec(src.split("def frame(k,t):")[0])
exec("# ---- 효과음"+src.split("# ---- 효과음")[1].split("def audio(k)")[0])
T0=0.9; FL=0.85
def frame(t):
    b=base.copy(); u=(t-T0)/FL
    if u>0:
        uu=min(1,u); e=1-(1-uu)**3                          # 빠르게 출발해 부드럽게 감속하며 도착(자연스러운 비행)
        x0,y0=CX+420,CY+110; x=x0+(CX-x0)*e; y=y0+(CY-y0)*e
        sc_=1.3-0.3*e; rot=5*(1-e); al=min(1,u*4)
        L=PILL.rotate(rot,expand=True,resample=Image.BICUBIC) if abs(rot)>0.3 else PILL
        put(b,L,x,y,al,sc_)
    return b.convert('RGB')
def audio():
    buf=np.zeros(int(DUR*SR),np.float32)
    def add(sig,t,g=1.0): s=int(t*SR); e=min(len(buf),s+len(sig)); buf[s:e]+=(sig[:e-s]*g).astype(np.float32)
    add(whoosh(FL*0.9),T0,0.8); add(tap(),T0+FL*0.9,0.5)
    buf=np.clip(buf*0.55,-1,1); return (buf*32767).astype(np.int16)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1380x540','-r','30','-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','v_A2.mp4'],stdin=subprocess.PIPE)
for i in range(int(DUR*FPS)): p.stdin.write(np.array(frame(i/FPS)).tobytes())
p.stdin.close(); p.wait()
w=wave.open('a_A2.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(audio().tobytes()); w.close()
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','v_A2.mp4','-i','a_A2.wav','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','ev_vid_A2.mp4'])
print('ok')
