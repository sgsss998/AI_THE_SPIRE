"""Reopen the ordinary route, try every physical Nightmare target and check both original branches."""
import gzip
import json
from .source import HERE,sim,campaign
from . import dream_edition as edition
from ...combat_edges.last_stops.choices.session import cards
def run():
    src=campaign.read(HERE/'cloak-carry.json');branches=[]
    for j in range(7):
        e,s,f=sim.at(edition,src['seed'],src['actions']);menu=[i for i,v in enumerate(f.supported_actions) if v]
        assert menu==[105,*range(110,117)],menu
        obj=cards(e)[0];m=e._remaining_menu;rank=m.layout.remaining[j];wanted=obj[rank]
        f=sim.step(s,f,110+j);assert e._remaining_menu.layout.selected==(rank,)
        assert f.supported_actions[179] and f.supported_actions[172]
        if j==0:
            f=sim.step(s,f,179);assert not e._remaining_menu.layout.selected
            f=sim.step(s,f,110+e._remaining_menu.layout.remaining.index(rank));assert e._remaining_menu.layout.selected==(rank,)
        if j==6:
            f=sim.step(s,f,105);assert e._remaining_menu.layout.selected==(rank,) and not f.state.vector[17]
        f=sim.step(s,f,172)
        # The target remains in hand; Nightmare copies it on the following turn.
        assert any(c[1]==wanted[1] for c in cards(e)[0])
        branches.append(dict(action=110+j,target_id=wanted[1],name=e._source._backend.CARD_IDS[wanted[0]-1],upgraded=wanted[2],after=list(f.action_gaps)))
    receipts=[]
    for lab,j in [('one',1),('two',2)]:
        path=HERE/('DREAM_NATIVE_'+lab+'.json.gz')
        with gzip.open(path,'rt') as srcfile:r=json.load(srcfile)
        raw=[x['snapshot']['game_state'] for x in r['rows']]
        choose=raw[3]['screen_state']['hand'][j]
        assert choose['id']=='RitualDagger' and choose['misc']==400
        assert all(raw[k]['screen_state']['selected'][0]['uuid']==choose['uuid'] for k in (4,5))
        assert all(g['combat_state']['monsters'][2]['current_hp']==320 for g in raw)
        assert all(any(p['id']=='Curiosity' for p in g['combat_state']['monsters'][2]['powers']) for g in raw)
        assert any(p['id']=='Night Terror' and p['amount']==3 for p in raw[6]['combat_state']['player']['powers'])
        assert raw[7]['combat_state']['turn']==raw[6]['combat_state']['turn']+1
        receipts.append(dict(branch=lab,native=campaign.sha(path),physical_index=j,uuid=choose['uuid'],amount=3))
    campaign.write(HERE/'DREAM_CHECKS.json',dict(seed=src['seed'],prefix=len(src['actions']),branches=branches,actual=receipts,signature=edition.interface_signature().state_sha256))
    print(len(branches),len(receipts),flush=True)
if __name__=='__main__':run()
