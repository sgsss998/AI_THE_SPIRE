from . import source,edition
from ..following_combat.capture import legal,step,replay
import sys
for i in map(int,sys.argv[1:]) if sys.argv[1:] else source.CASES:
    job,row,a=source.case(i);e,s,f=replay(edition,job,a)
    print(i,'menu',f.page,legal(f),f.action_gaps,flush=True)
    for k in ([110] if i==1504 else [110,179,110,110,172]):
        if k not in legal(f):break
        f=step(s,f,k);print(' ',k,legal(f),f.page,f.action_gaps,flush=True)
