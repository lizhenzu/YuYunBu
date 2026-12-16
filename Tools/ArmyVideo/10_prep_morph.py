import cv2, numpy as np, json
from rembg import new_session, remove
from PIL import Image
sess = new_session('u2net_human_seg')
for k in (2, 3):
    rgb = np.asarray(Image.open(f'orig/h{k}.png').convert('RGB'))
    big = cv2.resize(rgb, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    m = np.asarray(remove(Image.fromarray(big), session=sess, only_mask=True)).astype(np.float32) / 255
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    Image.fromarray(np.dstack([big, (m * 255).astype(np.uint8)])).save(f'px_h{k}_fg.png')
    hard = (m > 0.2).astype(np.uint8) * 255; hard = cv2.dilate(hard, np.ones((25, 25), np.uint8))
    sm = cv2.resize(big, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA); hm = cv2.resize(hard, (sm.shape[1], sm.shape[0]))
    inp = cv2.inpaint(sm, hm, 9, cv2.INPAINT_TELEA); inp = cv2.resize(inp, (big.shape[1], big.shape[0]), interpolation=cv2.INTER_CUBIC)
    inp = cv2.GaussianBlur(inp, (0, 0), 4); a = (cv2.GaussianBlur(hard, (0, 0), 8) / 255.)[..., None]
    bg = (big * (1 - a) + inp * a).astype(np.uint8); Image.fromarray(bg).save(f'px_h{k}_bg.png')
    print(k, 'mask mean', float(m.mean()))
# 모자 조각: h3 - h2 차이
a = np.asarray(Image.open('orig/h2.png').convert('RGB')).astype(np.int16); b = np.asarray(Image.open('orig/h3.png').convert('RGB')).astype(np.int16)
d = np.abs(a - b).sum(-1); print('diff rows>40:', (d > 40).any(1).nonzero()[0][[0, -1]], 'cols', (d > 40).any(0).nonzero()[0][[0, -1]])
mk_ = (d > 45).astype(np.uint8); mk_[int(1168 * 0.30):] = 0
mk_ = cv2.morphologyEx(mk_, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); mk_ = cv2.morphologyEx(mk_, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(mk_); big_i = 1 + np.argmax(st[1:, 4]); mk_ = (lab == big_i).astype(np.uint8)
mk_ = cv2.dilate(mk_, np.ones((3, 3), np.uint8)); al = cv2.GaussianBlur(mk_.astype(np.float32), (0, 0), 1.2)
ys, xs = mk_.nonzero(); print('cap bbox', xs.min(), xs.max(), ys.min(), ys.max())
Image.fromarray(np.dstack([b.astype(np.uint8), (al * 255).astype(np.uint8)])).save('cap_full.png')
cv2.imwrite('cap_mask.png', mk_ * 255)
