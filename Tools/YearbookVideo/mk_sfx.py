import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ['x', 'G', 'x']
src = open(os.path.join(HERE, 'intro_options.py'), encoding='utf-8').read().split("if __name__")[0]
__file__ = os.path.join(HERE, 'intro_options.py')
exec(compile(src, 'io', 'exec'))
T = TG['poof'] + 1.1; make_sfx_g('introG_sfx.wav', T=T + 0.4); print('sfx ok', T)
