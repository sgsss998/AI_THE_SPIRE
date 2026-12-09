"""Pair each living enemy with its own observation row, including the final split Slime Boss board."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from experiments.sa_calibration_round3.fresh.replay import norm
from experiments.sa_calibration_round3.death.split import split_markers
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from ...double_split.coordinates import rows as monster_rows
from ..combined_combat import native_compare as controls
from ...seven_runner.native_retail import monster_id,native_frame
from ..hexaghost_terminal import edition
from ..hexaghost_burn.compare import compose
from . import observer,prefix

def run():
    folder=NATIVE/'development/random09/seven01'
    measurements={}
    prior=controls.methods.make_comparator
    def factory(sig):
        base=prior(sig)
        def compare(e,f,snap):
            issues=base(e,f,snap)
            g=snap['raw']['game_state'];cb=g.get('combat_state')
            if not cb or not f.state.vector[7]:return issues
            real=[m for m in cb['monsters'] if m['current_hp']>0 and not m['is_gone']]
            slots=[(i,r) for i,r in enumerate(monster_rows(native_frame(f))) if r[0] and r[1]>0]
            model=[r for i,r in slots]
            ids=e._source._backend.MONSTER_NAMES
            fingerprint=lambda m:(norm(m['id']),m['current_hp'],m['max_hp'],m['block'])
            match=[fingerprint(m) for m in real]==[(norm(monster_id(ids[int(r[0])-1])),*map(int,r[1:4])) for r in model]
            result={}
            if match:
                actor_pairs=[powers(m['powers'],r,0,'monsters') for m,r in zip(real,model,strict=True)]
                markers=split_markers(f.state.vector)
                for (i,r),pair in zip(slots,actor_pairs,strict=True):
                    if i<len(markers) and markers[i]:
                        pair['model']['split']=-1
                        pair['matched']=pair['original']==pair['model']
                result['different_actors']=[dict(index=i,enemy=real[i]['id'],**pair) for i,pair in enumerate(actor_pairs) if not pair['matched']]
                result['checked_actors']=len(actor_pairs)
            else:result['unpaired_living_roster']=True
            result['player_power']=powers(cb['player']['powers'],f.state.vector,898,'player')
            result['player_block']=[cb['player']['block'],int(f.state.vector[900])]
            result['player_energy']=[cb['player']['energy'],int(f.state.vector[901])]
            measurements[snap['session'],snap['sequence']]=result
            return issues
        return compare
    parent=SimpleNamespace(**dict(vars(controls),methods=SimpleNamespace(**dict(vars(controls.methods),make_comparator=factory))))
    report=compose(parent).adjudicate(folder,edition.__name__,True)
    seen=set();problems=[];actors=0
    for row in prefix.journal(folder/'ACTIONS.jsonl'):
        for phase in ('before','after'):
            snap=row[phase];key=snap['session'],snap['sequence']
            if key in seen or key not in measurements:continue
            seen.add(key);r=measurements[key]
            actors+=r.get('checked_actors',0)
            if r.get('unpaired_living_roster') or r.get('different_actors') or not r['player_power']['matched'] or any(r[n][0]!=r[n][1] for n in ('player_block','player_energy')):
                problems.append(dict(index=row['index'],phase=phase,measured=r))
    campaign.write(observer.HERE/'LIVING_POWERS_9.json',dict(edition=edition.__name__,signature=report['signature']['state_sha256'],
        journal=report['journal_sha256'],frames=len(seen),living_actors=actors,differences=problems))
    print(len(seen),actors,len(problems),str(problems[:1])[:400],flush=True)
if __name__=='__main__':run()
