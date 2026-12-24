import os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
S_ = os.environ['PV']
if sys.argv[1] == 'intro':
    import intro5 as I
    for n, f in enumerate((I.TOTAL - 75, I.TOTAL - 45)):
        cv2.imwrite(f'{S_}/intro{n}.png', cv2.cvtColor(I.fr_at(f), cv2.COLOR_RGB2BGR))
else:
    exec(open(os.path.join(HERE, 'final_movie.py'), encoding='utf-8').read().split("\nif __name__ ==")[0])
    mt = next(s for s in g['SC'] if s['layout'] == 'mosaic'); t0 = mt['t0']
    def grid(frames, name):
        ims = [cv2.cvtColor(cv2.resize(fr_at(f), (640, 360)), cv2.COLOR_RGB2BGR) for f in frames]
        while len(ims) % 3: ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f'{S_}/{name}.png', np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]))
    grid([int((t0 + d) * 30) for d in (2.0, 4.0, 5.4, 6.4, 7.6, 8.6)], 'mos')
    ff0 = int(np.ceil((TX0 + TE_CUT + GB.CH_T0) * 30))
    grid([ff0 + d for d in (0, 14, 27, 41, 56, 150)], 'move')
