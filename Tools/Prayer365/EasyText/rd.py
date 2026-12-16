import sys,json,time
from p365 import edit_form
a,b=sys.argv[1],sys.argv[2]; m=a[:2]
for i in range(int(a[2:]),int(b[2:])+1):
    d=f'{m}{i:02d}'; f=edit_form(d); time.sleep(0.4)
    print('=====',d,f['isReviewed']); print(f['body'])
