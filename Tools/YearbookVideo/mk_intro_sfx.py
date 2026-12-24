import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('YB_V5', '1'); os.environ.setdefault('YB_V4', '1'); out = sys.argv[1]; ARGV = sys.argv[:]
import combo as C
C.ns['make_sfx_g'](out, T=C.INTRO_T + 0.4); print('intro sfx ok', C.INTRO_T)
