"""Replay every public slot, cancel, reselect and settle against native UUIDs and a fresh physical outcome."""
import json,os,traceback
from .survey import CASES,HERE,IDS,campaign,replay,step
from . import edition,session
from ...wall.verify import legal
from ...grids.session import current_deck
from silent_env.action193 import choice_action
from ..reward_cohort.original import relic_class
from ..discovery_mechanics.survey import POT
from ...shop_range.followup.effects import POOL

def verify(i):
    row=campaign.read(CASES/f'{i}.json')
    traces=sorted(HERE.glob(f'RETAIL_{i}_*.json'))
    orig=campaign.read(traces[0]) if traces else None
    samples=campaign.read(HERE/'samples'/f'{i}.json')
    chosen=row['actions'][-1]
    entries=[]
    s0=orig['rows'][0] if orig else None
    native_grid=next(x for x in orig['rows'] if x['shown']) if orig else None
    seen=[r[2] for r in samples['rows']]
    if native_grid:assert native_grid['shown']==seen
    e,s,f=replay(edition,row['job'],row['actions'])
    if f.page=='WING_PRAYER_CONTINUE':f=step(s,f,110)
    def branch(j,pos):
        old=current_deck(e);states=[f.page]
        assert f.policy_mask and choice_action(j) in legal(f),(i,j,f.page,f.action_gaps,legal(f))
        assert list(f.state.vector[2684:2684+len(seen)])==[203+k for k in seen]
        if native_grid:
            assert f.state.vector[:3]==(native_grid['hp'],native_grid['max_hp'],native_grid['gold'])
            assert [e._source._backend.CARD_IDS[c[0]-1] for c in old]==[c[1] for c in native_grid['deck']]
        preview=step(s,f,choice_action(j))
        assert preview.state.vector[325+6*j]==1 and 172 in legal(preview) and 173 in legal(preview)
        listed=step(s,preview,173)
        assert current_deck(e)==old and listed.state.vector==f.state.vector and legal(listed)==legal(f)
        k=(j+1)%len(seen);pick=step(s,listed,choice_action(k));undo=step(s,pick,173)
        preview=step(s,undo,choice_action(j))
        pending=next((t for t in (orig or {}).get('rows',[]) if t.get('target','').startswith('potion ')),None)
        if pending and orig['selected']==pos:
            _,command,slot=pending['target'].split();slot=int(slot)
            preview=step(s,preview,(105 if command=='discard' else 70)+slot)
            assert preview.state.vector[325+6*j] and preview.state.vector[28] and preview.state.vector[17+slot]==0
        done=step(s,preview,172)
        assert done.policy_mask and 110 in legal(done)
        deck=current_deck(e);v=done.state.vector
        if orig and orig['selected']==pos:
            original=orig['rows'][-1]
            names=e._source._backend.CARD_IDS
            assert [[names[c[0]-1],int(c[1])] for c in deck]==[c[1:] for c in original['deck']]
            assert v[:3]==(original['hp'],original['max_hp'],original['gold'])
            assert done.state.vector[2771]==int(any(r[0]=='Lizard Tail' and r[1]==-2 for r in original['relics']))
        mapped=step(s,done,110);assert mapped.page=='DELEGATED' and mapped.state.vector[6]==5
        return dict(row=j,source_index=pos,face=samples['deck'][pos],retail_uuid=native_grid['deck'][pos][0] if native_grid else None,
                            legal_inputs=legal(f),preview=legal(preview),leave=legal(done),receipt=list(v[:3]),
                            deck=[list(c) for c in deck],map_floor=mapped.state.vector[3])
    for j,pos in enumerate(seen):
        rd,wr=os.pipe();pid=os.fork()
        if not pid:
            os.close(rd)
            try:payload=branch(j,pos)
            except BaseException:payload={'error':traceback.format_exc()}
            with os.fdopen(wr,'w') as out:json.dump(payload,out)
            os._exit(0)
        os.close(wr)
        with os.fdopen(rd) as result:payload=json.load(result)
        _,status=os.waitpid(pid,0)
        assert not status and 'error' not in payload,(i,j,payload)
        entries.append(payload)
    out=dict(i=i,seed=row['job']['seed'],process=row['job']['process_rng'],original=traces[0].name if orig else None,
             authority=campaign.sha(traces[0]) if orig else None,screen=entries[0]['legal_inputs'],rows=entries)
    campaign.write(HERE/'branches'/f'{i}.json',out)
    print(i,len(entries),'real' if orig else 'underlying',flush=True)

if __name__=='__main__':
    import sys
    (HERE/'branches').mkdir(exist_ok=True)
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):verify(i)
