from argparse import ArgumentParser
from importlib import import_module
from .run import HERE,follow,replay,write

def seek(tag,edition,source,seed,width,flavor):
    r=follow(seed,-width,0,cap=1600,flavor=flavor,edition=edition,from_record=HERE/source)
    r['independent_replay']=replay(r);write(HERE/(tag+'.json'),r)
    print(tag,len(r['actions']),r['peak'],r['end']['scene'],r['reason'],r['end']['hp'],r['seconds'],flush=True)
    return r
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('tag');p.add_argument('source');p.add_argument('edition')
    p.add_argument('--seed',type=int,default=54072728);p.add_argument('--width',type=int,default=36);p.add_argument('--flavor',type=int,default=10)
    a=p.parse_args();seek(a.tag,import_module(a.edition),a.source,a.seed,a.width,a.flavor)
