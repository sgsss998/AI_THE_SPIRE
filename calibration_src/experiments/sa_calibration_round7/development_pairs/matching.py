"""Try every pair of physical tiles from a naturally reached board with three interacting relic sets."""
from concurrent.futures import ProcessPoolExecutor
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import sha
from .. import campaign,matching_relic_sets as edition,physical_campaigns as before
from ..death_family.verify import to
from ..wall.verify import step,legal
from ..match_inventory.session import board
from ..match_board.observation import faces
from . import campaign as runner
import json

HERE=campaign.HERE/'development_pairs'
def start(ed):
    source=campaign.read(HERE/'match-input.json')
    return to(ed,source['seed'],source['actions'])

def branch(pair):
    x,y=pair
    e,s,f=start(edition)
    assert f.page==board.INTRO and f.policy_mask==f.supported_actions
    f=step(s,f,110);assert f.page==board.RULES
    f=step(s,f,110);assert f.page==board.PLAY
    def click(f,cell,attempts):
        obj=board.read_board(e._raw,attempts)
        return step(s,f,next(a for a,p in obj.bindings().items() if p==81+cell))
    v=f.state.vector;start_deck=board.deck(v);layout=faces(e,f)
    assert layout==v[3127:3151] and len(layout)==24 and 105 in legal(f)
    f=click(f,x,5);assert board.read_board(e._raw,5).first==x
    f=click(f,y,5)
    matched=layout[2*x:2*x+2]==layout[2*y:2*y+2]
    assert board.deck(f.state.vector)==start_deck+((tuple(layout[2*x:2*x+2]),) if matched else ())
    assert f.state.vector[:3]==v[:3] and f.state.vector[32:112]==v[32:112] and f.policy_mask==f.supported_actions
    return dict(first=x,second=y,first_card=layout[2*x:2*x+2],second_card=layout[2*y:2*y+2],matched=matched,
                deck_before=len(start_deck),deck_after=len(board.deck(f.state.vector)))

def run():
    assert sha(JAR)==RETAIL
    names=('relics.SneckoEye','relics.MeatOnTheBone','relics.OddlySmoothStone')
    methods=dump((*names,'events.shrines.GremlinMatchGame'))
    assert all(not any(k.startswith(('onObtainCard(','onPreviewObtainCard(','onMasterDeckChange(')) for k in methods[n]) for n in names)
    _,_,old=start(before);assert old.page=='DELEGATED' and old.action_gaps
    with ProcessPoolExecutor(3) as pool:
        tests=list(pool.map(branch,[(x,y) for x in range(12) for y in range(12) if x!=y],chunksize=2))
    e,s,f=start(edition);f=step(s,f,110);f=step(s,f,110)
    first=faces(e,f);f=step(s,f,105)
    assert not f.state.vector[17] and faces(e,f)==first
    while f.page==board.PLAY:
        f=step(s,f,next(a for a in legal(f) if 110<=a<122))
    assert f.page==board.COMPLETE and step(s,f,110).state.vector[6]==5
    src=campaign.read(HERE/'match-input.json')
    job=dict(index=0,seed=src['seed'],strategy=src['policy'])
    _,data=runner.worker(job,edition.__name__,2000);res=json.loads(data)
    campaign.write(HERE/'MATCH.json',dict(seed=src['seed'],old=old.action_gaps,prior_actions=len(src['actions']),
        original=RETAIL,relic_classes=names,original_event_methods=[m for m in methods['events.shrines.GremlinMatchGame'] if m.startswith(('buttonEffect','update('))],
        paired_tiles=tests,discarded_slot=0,returned_to_map=True,end=dict(reason=res['reason'],floor=res['engine_floor'],
        steps=len(res['actions']),first_issue=res['first_issue'],repeat=res['determinism']['matched'])))
    print(len(tests),res['reason'],res['engine_floor'],flush=True)

if __name__=='__main__':run()
