import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, '..', 'out'); S = 2; W, H = 1920, 1080
def font(n, s): return ImageFont.truetype(os.path.join(HERE, 'fonts', n), int(s))
import glob; FN = sorted(glob.glob(os.path.join(HERE, 'fonts', '*')))
MED = [f for f in FN if 'Medium' in f][0]; BOLD = [f for f in FN if 'Bold' in f and 'Extra' not in f][0]
def txt(name, text, size, fill, xy_right_bottom, font_path):
    f = ImageFont.truetype(font_path, size); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text(xy_right_bottom, text, font=f, fill=fill, anchor='rd'); im.save(os.path.join(O, name))
_f = ImageFont.truetype(MED, 19); _cx = W - 96 - _f.getlength('잠실새내교회') / 2; _ly = H - 88      # 타임라인 선 높이, 두 줄
_im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _d = ImageDraw.Draw(_im)
_d.text((_cx, _ly - 12), '잠실새내교회', font=_f, fill=(232, 238, 248, 215), anchor='mm'); _d.text((_cx, _ly + 14), '유년부', font=_f, fill=(232, 238, 248, 215), anchor='mm'); _im.save(os.path.join(O, 'footer.png'))
credit = sys.argv[1] if len(sys.argv) > 1 else 'Ship horn sound: "Deep Harbor Ship Horn" by BudgetPixel (CC BY 4.0)'
credit2 = 'Ending music: "Unbreakable Will" by StereojamMusic'
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(MED, 20)
d.text((W / 2, H - 92), 'Christmas music: "ROYALTY FREE Christmas Background Music" by MUSIC4VIDEO', font=f, fill=(225, 232, 245, 215), anchor='mm')
d.text((W / 2, H - 68), credit2, font=f, fill=(225, 232, 245, 215), anchor='mm'); d.text((W / 2, H - 44), credit, font=f, fill=(225, 232, 245, 215), anchor='mm'); im.save(os.path.join(O, 'credit.png'))
print(MED)
