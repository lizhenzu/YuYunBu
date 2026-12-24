# 여름수련회 시작 4초 (B안 배 돌진, 움직임 조금 느리게)
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'summer'))
import demo as D
DUR, LEAD = 4.0, 0.25                     # 제목 시작 0.25초 전부터 (배 쾅이 여름 주제곡의 쾅과 맞음)
_k = 5.4 / 4.0; _ti = np.linspace(0, 4.0, 4001)
_hit = ((_ti >= 0.75) & (_ti < 1.05)) | ((_ti >= 1.45) & (_ti < 1.75)); _slow = np.where(_hit, 1 + (_k - 1) * 0.35, _k)
_to = np.concatenate([[0], np.cumsum((_slow[1:] + _slow[:-1]) / 2 * np.diff(_ti))])
def frame(T):
    return np.clip(D.fb(float(np.interp(T, _to, _ti)))[0] + 0.5, 0, 255).astype(np.uint8)
def sfx(path):
    o = lambda t: float(np.interp(t, _ti, _to)); D.DUR = DUR
    D.sfx(path, [(o(.75), .9), (o(1.45), .8)], [(o(.1), o(.76)), (o(1.15), o(1.46))], o(1.6))
