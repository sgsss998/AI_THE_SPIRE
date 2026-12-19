"""Branch at consecutive turn boundaries, then replay the most successful tactical route from Neow."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic
from ....endgame_search import tournament as sim
from ....natural.run import fingerprint
from ..first import HERE,read,write
P=Path(__file__).resolve().parent

def compiler():
    source=(sim.HERE/'battle.cpp').read_text()
    source=source.replace('../natural/beam.hpp',str(sim.HERE.parent/'natural/beam.hpp'))
    a=source.index('static double quality(');b=source.index('static std::vector<int> raw',a)
    damage=(P/'poison_combo.cpp.inc').read_text().replace('double life=',(P/'dream_bonus.cpp.inc').read_text()+'\n    double life=').replace('+engine+combos','+engine+combos+cooperation')
    raw=source[b:source.index('static py::dict choose',b)]
    entire=source[:a]+damage+raw+(P/'segments.cpp.inc').read_text()
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'scorer.cpp';path.write_text(entire)
        return sim.build(tmp,path,'_r7_awakened_segments')
def metrics(x):
    hp=x['life']+27*x['fairy']
    phase=0 if x['phase']==2 else 320
    pressure=(phase+x['boss']-2*x['poison'])
    engine=5*x['ghost']+3*x['retain']+5*x['fumes']+.4*x['panache']+2*x['dex']
    threat=x['strength']+x['cults']*.08
    return (hp-.30*pressure+engine-threat*2.5,
            -pressure+.55*hp+6*x['poison']-.3*x['cults'],
            hp+engine*3-threat*8-.12*pressure,
            hp-pressure*.11-x['cults']*.9-5*x['used_catalyst']-3*threat,
            hp+12*x['ghost']+5*x['poison']+6*x['fumes']-pressure*.25,
            -pressure*.36+hp*1.2+engine*.4-threat*.8)
def run(source,name,edition,beam,keep,variants,seed,start_cut=None):
    model=import_module(edition);rec=read(HERE/source)
    cut=next(x['step']+1 for x in rec['milestones'] if x['floor']==49 and x['screen']==5) if start_cut is None else start_cut
    prior=rec['actions'][:cut];e,s,f=sim.at(model,rec['seed'],prior)
    solver=compiler();root=solver.initial(e._source._env);rng=Random(seed)
    layer=[dict(copy=root,all_moves=[])]
    progress=[];best_loss=None;best_path=[];wins=[];begin=monotonic()
    for hop in range(12):
        candidates={}
        for n,x in enumerate(layer):
            for v in range(variants):
                strategy=(47*hop+11*n+17*v+seed*13)%317
                for z in solver.stage(x['copy'],2,beam,strategy,5):
                    moves=x['all_moves']+z.pop('moves')
                    if z['outcome']==1:
                        wins.append((z['life'],moves));continue
                    if z['outcome']==2:
                        score=(z['phase'],-z['boss'],z['turn'])
                        if best_loss is None or score>best_loss:best_loss=score;best_path=moves
                        continue
                    if z['key'] in candidates:continue
                    z['all_moves']=moves;candidates[z['key']]=z
            if wins:break
        if wins or not candidates:
            progress.append(dict(stage=hop,alive=len(candidates),won=len(wins)))
            break
        rows=list(candidates.values())
        # Interleave offense, survival and engine scores; reserve two places for other legal lines.
        axes=[sorted(rows,key=lambda z:metrics(z)[j],reverse=True) for j in range(6)]
        seen=set();later=[]
        for rank in range(len(rows)):
            for axis in axes:
                best=axis[rank]
                if best['key'] in seen:continue
                seen.add(best['key']);later.append(best)
                if len(later)>=max(1,keep-2):break
            if len(later)>=max(1,keep-2):break
        rest=[r for r in rows if r['key'] not in seen];rng.shuffle(rest)
        layer=later+rest[:max(0,keep-len(later))]
        guide=max(layer,key=lambda x:(x['phase'],-x['boss']))
        progress.append(dict(stage=hop,alive=len(rows),kept=len(layer),leading={k:v for k,v in guide.items() if k not in ('copy','all_moves')},best_loss=best_loss))
        write(P/(name+'-search.json'),dict(source=source,edition=edition,seed=seed,width=beam,keep=keep,
              variants=variants,elapsed=round(monotonic()-begin,2),progress=progress))
    chosen=max(wins,key=lambda z:z[0])[1] if wins else best_path
    if not chosen:return
    actions=list(prior);problem=None
    for key,raw in chosen:
        if solver.key(e._source._env)!=key:problem={'reason':'physical position differs'};break
        for r in raw:
            matched=[n for n in sim.playable(e,s,r) if n is not None and f.supported_actions[n]]
            if not matched:problem=dict(raw=r,page=f.page,gaps=f.action_gaps);break
            actions.append(matched[0]);f=sim.step(s,f,matched[0])
        if problem:break
    ee,ss,ff=sim.at(model,rec['seed'],[]);digest=sha256()
    for a in actions:
        assert ff.supported_actions[a];digest.update(fingerprint(ff));ff=sim.step(ss,ff,a)
    assert (ff.state.vector,ff.supported_actions,ff.done)==(f.state.vector,f.supported_actions,f.done)
    v=f.state.vector
    end=dict(floor=int(v[3]),hp=int(v[0]),keys=v[12:15],done=f.done,page=f.page,gaps=f.action_gaps,monster_hp=[int(v[i]) for i in (994,1046,1098)])
    write(P/(name+'-route.json'),dict(source=source,edition=edition,signature=model.interface_signature().metadata(),seed=rec['seed'],
          branch_at=cut,actions=actions,trace=digest.hexdigest(),independent_replay=True,selection='targeted development turn search',
          physical_best_loss=best_loss,physical_wins=len(wins),public_divergence=problem,end=end,elapsed=round(monotonic()-begin,2),progress=progress))
    print(name,len(actions),end,problem,flush=True)
if __name__=='__main__':
    ap=ArgumentParser();ap.add_argument('source');ap.add_argument('name');ap.add_argument('--edition',required=True)
    ap.add_argument('--width',type=int,default=130);ap.add_argument('--keep',type=int,default=15);ap.add_argument('--variants',type=int,default=3);ap.add_argument('--seed',type=int,default=11);ap.add_argument('--start-cut',type=int,default=None)
    a=ap.parse_args();run(a.source,a.name,a.edition,a.width,a.keep,a.variants,a.seed,a.start_cut)
