# B안 개선 시안: 얇은 흰 테두리(본문 사진과 동일 4px) + 마지막 확대 사진도 사방 여백 + 테두리.   python group_finale_b.py B1|B2|B3 out.mp4 [t1,t2,..]
import os, sys, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
import group_finale as G
from group_finale import W, H, FPS, BEAT, sm, eo, bounce, PH, put_rot, bg, vignette, blend, tl, shade, T_THANK, T_2027, T_CH, cover
L = float(os.environ.get('FIN_L', 22.59)); BORD = 4
def framed(img, w, sc):
    """사진 + 흰 테두리: 화면에서 sc배로 보일 때 테두리가 BORD(4)px 이 되도록"""
    h = int(w * 9 / 16); b = max(2, int(round(BORD / sc))); ph = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    s = np.full((h + 2 * b, w + 2 * b, 4), 255, np.uint8); s[b:b + h, b:b + w, :3] = ph; return s
BIGW = 1560; FINI = 3; BIG = framed(PH[FINI], BIGW, 1.0)
BLUR = cv2.GaussianBlur(cv2.resize(PH[FINI], (W // 4, H // 4)), (0, 0), 6); BLUR = cv2.resize(BLUR, (W, H))
# v6: 우하단 푸터가 중앙 하단 교회 이름으로 변신하며 이동
TF_B3 = 0.3 + 6 * 1.5 * BEAT + 1.1 + 0.9; CH_T0 = TF_B3 + 5.3 + 2.0; CH_DUR = 1.8; CH_PX = 80
# v9: 우하단 두 줄 교회 이름이 중앙 하단으로 옮겨 가며 한 줄로 모임
def _word(txt):
    f = G.ImageFont.truetype(G.FM, CH_PX); d0 = G.ImageDraw.Draw(G.Image.new('RGBA', (4, 4))); bb = d0.textbbox((0, 0), txt, font=f, anchor='mm'); pad = 30
    ox, oy = pad - bb[0], pad - bb[1]; m = G.Image.new('L', (int(bb[2] - bb[0]) + 2 * pad, int(bb[3] - bb[1]) + 2 * pad), 0); G.ImageDraw.Draw(m).text((ox, oy), txt, font=f, fill=255, anchor='mm')
    return np.array(m, np.float32) / 255, (ox, oy), f.getlength(txt)
_W1, _W2 = _word('잠실새내교회'), _word('유년부')
_SP = G.ImageFont.truetype(G.FM, CH_PX).getlength(' '); _TOT = _W1[2] + _SP + _W2[2]
_F19 = G.ImageFont.truetype(G.FM, 19); _FX = W - 96 - _F19.getlength('잠실새내교회') / 2; _FY = H - 88
def church(fr, u):
    """u: CH_T0 부터의 초. 0 = 푸터(두 줄)와 같은 자리·크기·색, CH_DUR = 중앙 하단 큰 글자 한 줄"""
    if u < 0: return fr
    p = sm(u / CH_DUR); pop = 0.12 * math.sin(math.pi * min(1.0, max(0.0, (u - CH_DUR) / 0.45)))
    bump = 1 + 0.22 * math.sin(math.pi * p) + pop; size = (19 + 21 * p) * bump; k = size / CH_PX
    gold = math.sin(math.pi * p) ** 0.8; col = np.array([232, 238, 248], np.float32) * (1 - p) + np.array([240, 244, 252], np.float32) * p; col = col * (1 - gold) + np.array([255, 214, 112], np.float32) * gold
    al = 215 / 255 + (0.95 - 215 / 255) * p
    a = np.zeros((H, W), np.float32)
    for (mask, anc, wd), dy, dx in ((_W1, -12, -_TOT / 2 + _W1[2] / 2), (_W2, 14, _TOT / 2 - _W2[2] / 2)):
        qx = sm(u / (0.3 * CH_DUR)); qy = sm((u - 0.3 * CH_DUR) / (0.4 * CH_DUR))      # 옆으로 먼저 벌어진 뒤 높이를 맞춤(글자끼리 겹치지 않게)
        x = _FX + (W / 2 - _FX) * p + dx * k * qx; y = _FY + dy * (1 - qy) + (H * 0.885 - _FY) * p      # 위로 뜨지 않고 곧게 이동(위 문구와 겹치지 않게)
        M = np.float32([[k, 0, x - anc[0] * k], [0, k, y - anc[1] * k]]); a = np.maximum(a, cv2.warpAffine(mask, M, (W, H), flags=cv2.INTER_LINEAR))
    if p > 0.001:
        sh = cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 4]]), (W, H)) * 0.55 * p; fr = (fr * (1 - sh[..., None])).astype(np.uint8)
    a3 = (a * al)[..., None]; return np.clip(fr * (1 - a3) + col * a3, 0, 255).astype(np.uint8)
def lines(fr, t0, t):
    u = t - t0
    fr = blend(fr, T_2027, W / 2, H * 0.715 + (1 - eo(u / 0.9)) * 26, eo(u / 0.9))
    fr = blend(fr, T_THANK, W / 2, H * 0.805 + (1 - eo((u - 1.0) / 0.9)) * 26, eo((u - 1.0) / 0.9))
    return church(fr, t - CH_T0)
def finale(fr, t, tf, c0, a0, s0):
    """tf: 확대 시작. 카드(c0 위치, a0 각도, s0 배율) → 화면 가득(사방 여백+테두리) → 위로 올라가며 자막"""
    u1 = sm((t - tf) / 1.7); u2 = sm((t - (tf + 3.7)) / 1.4)
    sc_full = 0.80 * H / BIG.shape[0]; sc_up = 0.52 * H / BIG.shape[0]
    sc = s0 + (sc_full - s0) * u1; sc = sc + (sc_up - sc_full) * u2
    sc *= 1 + 0.025 * sm((t - tf - 5.0) / 12.0); cx = c0[0] + (W / 2 - c0[0]) * u1; cy0 = c0[1] + (H / 2 - c0[1]) * u1; cy = cy0 + (H * 0.34 - H / 2) * u2; ang = a0 * (1 - u1)
    # 흐린 사진 배경이 서서히
    a = 0.55 * sm((t - tf) / 1.7); fr = cv2.addWeighted(fr, 1 - a, (BLUR * 0.45).astype(np.uint8), a, 0); fr = vignette(fr, 0.4)
    fr = put_rot(fr, BIG, cx, cy, ang, sc, 1.0)
    return lines(fr, tf + 5.3, t) if t > tf + 5.3 else fr
# ---------------- B1: 양옆에서 날아와 튕기며 쌓임
POS1 = [(-300, -60, -7), (330, -110, 6), (-90, 120, -3), (400, 170, 8), (-420, 190, 5), (120, -20, -5), (0, 30, 0)]
SC1 = 0.58; CARD1 = [framed(p, 1000, SC1) for p in PH]
def frameB1(t):
    fr = bg(t); step = 2 * BEAT; tf = 0.3 + 6 * step + 0.9
    for i in range(7):
        t0 = 0.3 + i * step; u = (t - t0) / 0.7
        if u <= 0: continue
        if t > tf and i == 6: continue
        dx, dy, a = POS1[i]; side = -1 if i % 2 == 0 else 1; e = bounce(u); x0 = W / 2 + side * 1500; y0 = H / 2 - 600
        cx = x0 + (W / 2 + dx - x0) * min(1, eo(u)); cy = y0 + (H / 2 + dy - y0) * min(1, eo(u)); ang = a + side * 40 * (1 - eo(u))
        al = 1.0 if t <= tf else max(0.0, 1 - (t - tf) / 1.0)
        fr = put_rot(fr, CARD1[i], cx, cy, ang, SC1 * (0.9 + 0.1 * e), al)
    if t > tf: fr = finale(fr, t, tf, (W / 2 + POS1[6][0], H / 2 + POS1[6][1]), POS1[6][2], SC1)
    return fr
# ---------------- B2: 위에서 살랑살랑 떨어져 2줄 콜라주 벽을 만든다
SC2 = 0.50; CARD2 = [framed(p, 1000, SC2) for p in PH]
ROW = [(W * 0.22, H * 0.28), (W * 0.50, H * 0.26), (W * 0.78, H * 0.28), (W * 0.15, H * 0.70), (W * 0.38, H * 0.72), (W * 0.62, H * 0.70), (W * 0.86, H * 0.72)]
ANG2 = [-3, 2, -2, 3, -2, 2, -3]
ORD2 = [0, 1, 2, 3, 4, 5, 6]
def frameB2(t):
    fr = bg(t); step = 1.5 * BEAT; tf = 0.3 + 6 * step + 1.5 + 0.6
    for n in range(7):
        i = ORD2[n]; t0 = 0.3 + n * step; u = (t - t0) / 0.9
        if u <= 0: continue
        x, y = ROW[i]; e = eo(u); sw = math.sin(u * 7) * 25 * (1 - e)
        cy = -300 + (y + 300) * e + 0; cx = x + sw; ang = ANG2[i] + 25 * (1 - e) * (1 if i % 2 else -1); bump = 1 + 0.06 * math.sin(min(1, u) * math.pi) * (1 if u < 1 else 0)
        al = 1.0 if t <= tf else (max(0.0, 1 - (t - tf) / 1.0) if i != 6 else 1.0)
        if i == 6 and t > tf: continue
        fr = put_rot(fr, CARD2[i], cx, cy, ang, SC2 * bump, al)
    if t > tf: fr = finale(fr, t, tf, ROW[6], ANG2[6], SC2)
    return fr
# ---------------- B3: 아래에서 부채꼴로 펼쳐지며 올라옴(카드 펼치기) → 가운데 카드가 확대
SC3 = 0.52; CARD3 = [framed(p, 1000, SC3) for p in PH]
def fan(i):
    k = i - 3; return (W / 2 + k * 210, H * 0.70 - abs(k) * 95, -k * 9.0)      # v9: V자 (양끝 높고 가운데 낮게)
def frameB3(t):
    fr = bg(t); step = 1.5 * BEAT; tf = 0.3 + 6 * step + 1.1 + 0.9; ORD = [0, 6, 1, 5, 2, 4, 3]
    for n, i in enumerate(ORD):
        t0 = 0.3 + n * step; u = (t - t0) / 0.8
        if u <= 0: continue
        if i == 3 and t > tf: continue
        fx, fy, fa = fan(i); e = eo(u); cx = W / 2 + (fx - W / 2) * e; cy = H + 300 + (fy - H - 300) * e; ang = fa * e + (1 - e) * (-30 if i < 3 else 30); s = SC3 * (0.5 + 0.5 * e) * (1 + 0.05 * math.sin(min(1, u) * math.pi))
        al = 1.0 if t <= tf else max(0.0, 1 - (t - tf) / 1.0)
        fr = put_rot(fr, CARD3[i], cx, cy, ang, s, al)
    if t > tf: fr = finale(fr, t, tf, fan(3)[:2], 0.0, SC3)
    return fr
FR = dict(B1=frameB1, B2=frameB2, B3=frameB3)
if __name__ == '__main__':
    v = sys.argv[1]; out = sys.argv[2]; fn = FR[v]; n = int(L * FPS)
    if len(sys.argv) > 3:
        ts = [float(x) for x in sys.argv[3].split(',')]; ims = [cv2.cvtColor(cv2.resize(fn(t), (640, 360)), cv2.COLOR_RGB2BGR) for t in ts]
        while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)])); sys.exit()
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(n): ff.stdin.write(np.ascontiguousarray(fn(f / FPS)).tobytes())
    ff.stdin.close(); ff.wait()
