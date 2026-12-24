# 전체 영상 = 오프닝 G(금빛 점 → 타임테이블 → 모래 → 문구 → 점이 시간표로) + 본편(render4). 효과음 없음.
#   python full_movie.py out_silent.mp4      (작업 폴더에서)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('YB_NOTITLE', '1'); os.environ.setdefault('YB_T0', '0.8')
__file__ = os.path.join(HERE, 'render4.py')
exec(compile(open(__file__, encoding='utf-8-sig').read().split("if __name__")[0], 'render4', 'exec'))
isrc = open(os.path.join(HERE, 'intro_options.py'), encoding='utf-8').read()
exec(compile(isrc[isrc.index('def pick('):isrc.index("if __name__")], 'intro', 'exec'))
NZ = (np.random.RandomState(1).randn(H, W, 1) * 0.8).astype(np.float32)      # 고정 디더 노이즈(남색 그라디언트 띠 방지, 깜빡임 없음)
BG = np.clip(BG.astype(np.float32) + NZ, 0, 255).astype(np.uint8)
INTRO_T = 0.0 if os.environ.get('YB_NOINTRO') else TG['poof'] + 1.1; NI = int(round(INTRO_T * FPS)); NB = TOTAL_F
TOTAL = NI + NB
print('전체', round(TOTAL / FPS), '초 (오프닝', round(INTRO_T, 1), '+ 본편', round(NB / FPS), ')', file=sys.stderr)
def fall(i): return frameG(i) if i < NI else frame(i - NI)
if __name__ == '__main__':
    out = sys.argv[1]
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-crf', os.environ.get('YB_CRF', '17' if S > 1 else '22'), '-preset', 'slow' if S > 1 else 'veryfast', '-pix_fmt', 'yuv420p',
                           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(TOTAL):
        ff.stdin.write(np.ascontiguousarray(fall(i)).tobytes())
        if i % 600 == 0: print(f'{i}/{TOTAL}', file=sys.stderr, flush=True)
    ff.stdin.close(); ff.wait()
    D = TOTAL / FPS; bpm = 72; bars = int(D / (4 * 60 / bpm)) + 1
    def e(tm):
        if tm < INTRO_T: return 0.25
        tb = tm - INTRO_T
        if tb > TX0: return 0.25
        k = bisect.bisect_right(T0S, tb) - 1; return 0.3 if k < 0 else (0.72 if SC[min(k, len(SC) - 1)]['title'] else 0.5)
    json.dump(dict(bpm=bpm, total_beats=int(D * bpm / 60), energy=[e(b * 4 * 60 / bpm) for b in range(bars)], cuts=[]), open('cues_full.json', 'w'))
    json.dump([dict(t=s['t0'], date=s['date'], photos=[q['full'] for q, _ in s['photos']]) for s in SC], open('selection_full.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    allp = [q['pid'] for s in SC for q, _ in s['photos']]; print('사용 사진', len(allp), '중복', len(allp) - len(set(allp)), file=sys.stderr)
