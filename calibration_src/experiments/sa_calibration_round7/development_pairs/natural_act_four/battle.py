"""Plan alternate combat choices on scratch copies and accept only a genuinely playable public victory."""
import sys,json
from . import arena
from ..act_two_registered_grids.paired import fork_test
from ...deep_state.natural import run as natural
from ...deep_state.endgame_search import tournament,champ
from ...deep_state.gremlin_leader.verify import at
from experiments.sa_calibration_round3.fresh.replay import model
from ...episode import snapshot

def play(e,s,f,result,planner):
    inputs=[];index=0
    def send(a):
        nonlocal f
        f=natural.step(s,f,a);inputs.append(int(a))
    for expected,moves in result['moves']:
        if planner.key(e._source._env)!=expected and 172 in [i for i,ok in enumerate(f.supported_actions) if ok]:
            send(172)
        if planner.key(e._source._env)!=expected:
            return dict(verified=False,why='changed physical state',inputs=inputs,index=index,final=snapshot(f))
        for move in moves:
            candidates=[a for a in natural.playable(e,s,move) if a is not None and f.supported_actions[a]]
            if not candidates:
                return dict(verified=False,why='unavailable public target '+str(move),inputs=inputs,index=index,final=snapshot(f))
            try:send(candidates[0])
            except (ValueError,RuntimeError,AssertionError,IndexError,KeyError) as err:
                return dict(verified=False,why=str(err),inputs=inputs,index=index,final=snapshot(f))
        index+=1
    v=f.state.vector;alive=v[0]>0 and not f.done and (v[6]!=9 or not v[7])
    return dict(verified=bool(alive and any(f.supported_actions)),why='checked',inputs=inputs,index=index,final=snapshot(f))

def run(file,floor,label=None):
    rec=json.loads((arena.HERE/file).read_bytes());seed=rec['seed'];entry=next(x for x in rec['checkpoints'] if x['floor']==floor)
    prefix=rec['actions'][:entry['step']];e,s,f=at(arena.edition,seed,prefix);v=f.state.vector
    assert v[3]==floor and v[6]==9 and v[7] and not f.done
    m=model(f,e);actors=[x.get('id') for x in m.get('monsters',[])]
    print('START',seed,floor,entry,actors,flush=True)
    records=[];best=None;stem=label or f'{seed}-{floor}-search'
    for width,variants in [(200,12),(520,22),(900,18)]:
        for variant in range(variants):
            p=tournament.solver() if variant%3!=2 else champ.planner()
            raw=p.plan(e._source._env,width,variant)
            report={k:w for k,w in raw.items() if k!='moves'};report.update(width=width,trial=variant)
            if raw['win']:
                r=fork_test(play,e,s,f,raw,p);report.update(r)
                if r['verified']:
                    cand=dict(seed=seed,floor=floor,source=file,actors=actors,entry=entry,actions=prefix+r['inputs'],final=r['final'],width=width,variant=variant)
                    if not best or r['final']['hp']>best['final']['hp']:
                        best=cand;arena.write(arena.HERE/(stem+'-win.json'),best)
            records.append(report);arena.write(arena.HERE/(stem+'.json'),dict(seed=seed,source=file,entry=entry,actors=actors,runs=records))
            if variant%4==0 or raw['win']:print(width,variant,raw['win'],raw['remaining'],report.get('verified'),report.get('why'),flush=True)
            if best and (best['final']['hp']>=v[0]*.85 or sum(x.get('verified',False) for x in records)>=2):return
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),*sys.argv[3:])
