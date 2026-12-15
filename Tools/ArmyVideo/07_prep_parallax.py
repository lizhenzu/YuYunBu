import cv2, numpy as np, json
from rembg import new_session, remove
from PIL import Image
found={r['no']:r for r in json.load(open('keep.json'))}
sess=new_session('u2net_human_seg')
for no in [17]:   # 입체 효과는 이 사진 1장만 (군중 사진은 사람 분리가 깨짐)
    r=found[no]; im=cv2.imread('orig/'+r['f']); s=2000/max(im.shape[:2])  # 최종본은 4000으로 올릴 것; im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
    m=np.asarray(remove(Image.fromarray(rgb),session=sess,only_mask=True)).astype(np.float32)/255
    m=cv2.GaussianBlur(m,(0,0),1.5)
    fg=np.dstack([rgb,(m*255).astype(np.uint8)]); Image.fromarray(fg).save(f'px_{no}_fg.png')
    hard=(m>0.2).astype(np.uint8)*255; hard=cv2.dilate(hard,np.ones((25,25),np.uint8))
    sm=cv2.resize(im,None,fx=0.25,fy=0.25,interpolation=cv2.INTER_AREA); hm=cv2.resize(hard,(sm.shape[1],sm.shape[0]))
    inp=cv2.inpaint(sm,hm,9,cv2.INPAINT_TELEA); inp=cv2.resize(inp,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC)
    inp=cv2.GaussianBlur(inp,(0,0),4); a=(cv2.GaussianBlur(hard,(0,0),8)/255.)[...,None]
    bg=(im*(1-a)+inp*a).astype(np.uint8); cv2.imwrite(f'px_{no}_bg.jpg',bg,[cv2.IMWRITE_JPEG_QUALITY,92])
    print(no,'ok',im.shape, float(m.mean()))
