"""Delay the existing Forge Potion until turn seven. All other actions up to the split stay fixed."""
from pathlib import Path
from ..from_neow.plan import HERE as PRIOR, source, edition, elite_prefix
from ...following_combat.capture import replay,step,legal
from ...combined_hand_and_sear import campaign
from ....ordinary_pairs.horn import cards

HERE=Path(__file__).resolve().parent


def run():
    p=source.campaign.read(PRIOR/'bound_grid/PLAN.json')
    old=[r['action'] for r in p['rows']]
    assert len(old)==315 and old[280]==70 and old[313:]==[0,170]
    order=old[:280]+old[281:313]+[70]+old[313:]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,p['job'],[]);rows=[]
        def go(a):
            nonlocal f
            assert a in legal(f),(len(rows),a,f.page,legal(f))
            before=elite_prefix.snapshot(e,f);f=step(s,f,a)
            rows.append(dict(before=before,action=a,after=elite_prefix.snapshot(e,f)))
        for a in order:go(a)
        assert not f.done and f.state.vector[0]==2 and f.state.vector[3]==16
        record=[]
        for target,face in ((0,'Dagger Throw'),(2,'Neutralize'),(4,'Dash')):
            hand=[e._source._backend.CARD_IDS[x[0]-1] for x in cards(e)[0]]
            action=10+target*10+hand.index(face)
            go(action);record.append(action)
            if face=='Dagger Throw':
                discard=110+[e._source._backend.CARD_IDS[x[0]-1] for x in cards(e)[0]].index('Slimed')
                go(discard);go(172);record.extend([discard,172])
        go(170)
        print('remaining',f.done,f.state.vector[0],f.page,legal(f),flush=True)
        assert f.done and f.state.vector[0]==0
        source.campaign.write(HERE/'PLAN.json',dict(seed=p['seed'],job=p['job'],edition=edition.__name__,signature=p['signature'],
            completion='registered_route_ended',source_plan=source.campaign.sha(PRIOR/'bound_grid/PLAN.json'),shifted='hold original input 281 until immediately before original input 314',
            after_surviving=record+[170],rows=rows))


if __name__=='__main__':run()
