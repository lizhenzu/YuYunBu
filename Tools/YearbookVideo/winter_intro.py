# 겨울성경학교 시작 4초 (C안 로켓 번쩍)
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'summer')); sys.path.insert(0, os.path.join(HERE, 'winter'))
import demo as D
import demo_w as WD
D.sfx = WD._sfx                                   # 여름 효과음에는 로켓 소리가 섞이지 않게
def frame(T):
    return np.clip(WD.fc(T) + 0.5, 0, 255).astype(np.uint8)
def sfx(path):
    D.DUR = 4.0; WD.FLY[:] = [(0.1, 1.35, 0.9), (1.55, 2.3, 0.7)]
    WD.sfx_rocket(path, [(0.75, 1.1), (2.3, 0.5)], [(0.1, 0.76), (1.55, 2.3)], 0.95)
