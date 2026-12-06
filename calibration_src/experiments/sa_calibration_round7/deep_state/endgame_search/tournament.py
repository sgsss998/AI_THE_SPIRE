from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from ..natural.run import HERE as NAT,build,read,write,replay,follow,playable
from ..gremlin_leader.verify import at,step
from ..collector import with_torches as ed
HERE=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def solver():
    with TemporaryDirectory() as d:return build(d,HERE/'battle.cpp','_r7_endgame_search')

def start(q):
    return q['actions'][:next(x['step']+1 for x in q['milestones'] if x.get('floor')==32 and x.get('screen')==5)]

def run(name,limit,width):
    q=read(NAT/name);seed=q['seed'];prefix=start(q);eng,s,f=at(ed,seed,prefix);search=solver();rows=[]
    begin=monotonic()
    for variant in range(limit):
        out=search.plan(eng._source._env,width,variant);seq=out.pop('moves')
        row=dict(variant=variant,**out,length=len(seq));rows.append(row)
        if variant%8==0 or out['win']:print(seed,width,row,flush=True)
        write(HERE/f'tournament-{seed}-{width}.json',dict(seed=seed,prefix=len(prefix),width=width,seconds=round(monotonic()-begin,2),rows=rows))
        if out['win']:
            e,ss,ff=at(ed,seed,prefix);line=list(prefix);why=None
            for h,moves in seq:
                if search.key(e._source._env)!=h:why='different physical turn state';break
                for sim in moves:
                    translated=[a for a in playable(e,ss,sim) if a is not None and ff.supported_actions[a]]
                    if not translated:why=f'no public mapping for raw {sim}';break
                    a=translated[0];ff=step(ss,ff,a);line.append(a)
                if why:break
            row['physical_public_inputs']=len(line)-len(prefix);row['divergence']=why;write(HERE/f'win-{seed}-{variant}.json',dict(source=name,row=row,actions=line))
            print('public replay',row,flush=True)
            if not why:
                result=follow(seed,-90,0,edition=ed,explicit_actions=line,opening_record={},flavor=62,defensive=True,commit_choices=True,boss_style=6)
                result['independent_replay']=replay(result);write(HERE/f'route-{seed}.json',result)
                print('natural route',result['peak'],result['reason'],result['end']['scene'],len(result['actions']),flush=True)
                return
if __name__=='__main__':
    c=ArgumentParser();c.add_argument('name');c.add_argument('--variants',type=int,default=48);c.add_argument('--width',type=int,default=128)
    a=c.parse_args();run(a.name,a.variants,a.width)
