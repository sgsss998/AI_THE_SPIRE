from pathlib import Path
import gzip
import json
from ....grids.verify import step
from ....wall.verify import legal
from ....event_results import session as game
from ...following_combat.capture import replay
from .. import baseline
from . import edition,session
HERE=Path(__file__).resolve().parent


def receipt(frame):
    v=frame.state.vector
    return dict(page=frame.page,gaps=frame.action_gaps,actions=legal(frame),gold=int(v[2]),hp=int(v[0]),floor=int(v[3]),
                deck=game.deck(v),relics=game.relics(v),belt=list(v[17:17+int(v[16])]),
                offers=[list(v[j:j+6]) for j in range(322,706,6) if v[j]])


def check(case,case_number,alternate=False):
    old=json.load(gzip.open(HERE.parent/f"route-{case['index']}.json.gz"))
    e,s,f=replay(edition,case['job'],old['actions'])
    frames=[]
    def take(a):
        nonlocal f
        assert a in legal(f),(case['index'],a,receipt(f))
        frames.append(dict(action=a,before=receipt(f)))
        f=step(s,f,a)
    def claim(kind):
        obj=e._inner.delegate._reward
        aid=next(a for a,(k,v) in obj.choices.items() if k==kind)
        take(aid)
    original=receipt(f)
    assert original['page']=='COMBAT_REWARD' and not original['gaps'] and 171 in original['actions'],(case['index'],original)
    owner=e._inner.delegate._reward
    assert isinstance(owner,session.MaskReward)
    assert [r[0] for r in original['offers']]==([4,2,3,15] if any(r[0]==3 for r in owner.rows) else [4,2,15])
    if not alternate:
        gold=next(r[1] for r in original['offers'] if r[0]==4)
        for k in (('gold','relic') if case_number%2 else ('relic','gold')):claim(k)
        assert f.state.vector[2]==original['gold']+gold and game.relics(f.state.vector)==original['relics']+((session.MASK,0),)
        if any(r[0]==3 for r in owner.rows):
            belt=receipt(f)['belt'];claim('dismiss');assert receipt(f)['belt']==belt and not any(r[0]==3 for r in owner.rows)
        claim('open');take(177);claim('open')
        start=len(original['deck']);k=case_number%3;v=f.state.vector
        selected=(int(v[322+6*k+1]),int(v[322+6*k+2]));take(110+k)
        assert game.deck(f.state.vector)==original['deck']+(selected,) and not any(r[0]==1 for r in owner.rows)
    take(171)
    assert f.state.vector[6]==5 and f.state.vector[0]==original['hp'], receipt(f)
    if alternate:
        assert game.deck(f.state.vector)==original['deck'] and game.relics(f.state.vector)==original['relics'] and f.state.vector[2]==original['gold']
    return dict(index=case['index'],seed=case['seed'],from_neow=len(old['actions']),alternate=alternate,frames=frames,after=receipt(f))


def run():
    proofs=[]
    for i,c in enumerate(baseline.cases()):
        if c['index'] not in {2177,2299,4908,5286,6280}:continue
        proofs.append(check(c,i));print('passed',c['index'],len(proofs[-1]['frames']),flush=True)
        if i==0:proofs.append(check(c,i,True))
    assert len(proofs)==6
    (HERE/'RESULT.json').write_text(json.dumps(dict(signature=edition.interface_signature().state_sha256,branches=proofs),indent=2)+'\n')
if __name__=='__main__':run()
