import sys,os,json
HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(HERE,'final_movie.py'),encoding='utf-8').read().split("\nif __name__ ==")[0])
SC=g['SC']; T0S=g['T0S']; TRN=g['TRNAME']; EVF=g['EVFIRST']
pids=[q['pid'] for s in SC for q,_ in s['photos']]
xm=[s for s in SC if s.get('title')=='성탄발표회']; xp=sum(len(s['photos']) for s in xm if s['layout']!='mosaic')
_k=[i for i,x in enumerate(SC) if x['layout']=='clip']; CL=(SC[_k[0]]['t0'],SC[_k[0]]['dur']) if _k else (None,None)
meta=dict(group_t0=TX0+TE_CUT,clip_t0=CL[0],clip_dur=CL[1],TX0=TX0,TAIL_T0=TAIL_T0,total_frames=TOTAL,fps=30,tr=[round(T0S[k],3) for k in sorted(TRN)],ev=[[round(T0S[k],3),v] for k,v in EVF.items()],
          photos=len(pids),unique=len(set(pids)),xmas_photos=xp,scenes=len(SC),mosaic_pid=g['MOS_P']['pid'] if g['MOS_P'] else None,mosaic_name=g['MOS_P']['name'] if g['MOS_P'] else None)
def _sec(title, last):
    a = next(s['t0'] for s in SC if s.get('title') == title); b = next(s['t0'] for s in SC if s['t0'] > a and s['date'] > last); return [a, b]
meta['sec_winter'] = _sec('겨울성경학교', '2026-03-01'); meta['sec_summer'] = _sec('여름성경학교', '2026-08-02')
meta['titles'] = [[s['t0'], s['t0'] + s['dur'] + 0.15] for s in SC if s['layout'] == 'title']
meta['titles_small'] = [s['t0'] + 0.45 for s in SC if s.get('small')]
meta['swirl_t'] = TX0 + TE_CUT
meta['perf_t'] = TX0 + E.PERF[1]
import math; meta['foot_frame'] = math.ceil((TX0 + TE_CUT + GB.CH_T0 - 0.3) * FPS)
# v14: 모든 시각을 끼워 넣은 뒤의 시간으로
O_ = lambda t, b=False: PC.out_time(OPS, t, b)
for k_ in ('group_t0', 'clip_t0', 'TX0', 'TAIL_T0', 'swirl_t', 'perf_t'):
    if meta[k_] is not None: meta[k_] = O_(meta[k_])
meta['tr'] = [round(O_(t), 3) for t in meta['tr']]; meta['ev'] = [[round(O_(t), 3), v] for t, v in meta['ev']]
meta['titles_small'] = [O_(t) for t in meta['titles_small']]
meta['logos'] = []
for key_, nm_ in (('sec_winter', '겨울성경학교'), ('sec_summer', '여름성경학교')):
    a_, b_ = meta[key_]; meta['logos'].append([PC.LOGOS[nm_], O_(a_, True), O_(a_)]); meta[key_] = [O_(a_, True), O_(b_, True)]
meta['titles'] = [[O_(a, True) - (0 if O_(a) - O_(a, True) > 2 else 0.45), O_(b)] for a, b in meta['titles']]
meta['foot_frame'] = int(round(O_(meta['foot_frame'] / FPS) * FPS))
meta['added_sec'] = sum(o[2] for o in OPS) / FPS
json.dump(meta,open(os.path.join(HERE,'..','out','meta.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print({k:v for k,v in meta.items() if k not in ('tr','ev')}); print('mosaic photo reused in body:', meta['mosaic_pid'] in [q['pid'] for s in SC if s['layout']!='mosaic' for q,_ in s['photos']])
