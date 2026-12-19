"""Win the same natural fourth-floor room in both environments and inspect the concrete offer."""
import json
from tempfile import TemporaryDirectory
from . import source,edition,original
from ..registered_looter_bowl import capture as old
from ..event_deck_selection import live
from ...death_family.thief_rewards.observation.build import build
def run():
    h=source.HERE;i=4741;e,s,f=source.before(i,edition)
    doc=source.campaign.read(h/f'RETAIL_{i}.json');cfg=doc['inputs']
    with TemporaryDirectory() as t:rng=build(t,old.HERE/'capture.cpp','_r7_bowl_looter_streams')
    words=rng.read(e._source._env)
    for k in ('treasure','card','potion'):words[k]=[int(w)%(1<<64) if j<2 else int(w) for j,w in enumerate(words[k])]
    moves=[20,11];cfg.update(loot=words,commands=[original.cards.command(a) for a in moves])
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.choke='+str(root)]
    result=live.run(cfg['seed'],'choke-horn-victory',[h/'ChokeRoom.java',h/'LootRng.java'],h/'reward_peer.py',prep)
    result.pop('last',None);result.update(peer=source.campaign.sha(h/'reward_peer.py'),inputs=cfg)
    source.campaign.write(h/'RETAIL_VICTORY.json',result)
    raw=[]
    for a in moves:
        assert a in source.legal(f);f=source.step(s,f,a);raw.append(dict(page=f.page,hp=f.state.vector[0],gold=f.state.vector[2],allowed=source.legal(f),gaps=f.action_gaps))
    choices=e._raw.choice_metadata['choices']
    model_gold=[int(z['parameters'][0]) for z in choices if z['kind_name']=='GOLD']
    pack=[(int(z['parameters'][0]),int(z['parameters'][1])) for z in choices if z['kind_name']=='CARD']
    native_offer=result['rows'][-2]['rewards'];native_pack=result['rows'][-1]['cards']
    ids=e._source._backend.CARD_IDS
    cards=[[ids[i-1],up] for i,up in pack]
    assert model_gold==[q['gold'] for q in native_offer if q['reward_type']=='GOLD'] and cards==native_pack,(model_gold,cards,native_offer,native_pack)
    assert raw[-1]['allowed']==[110,111,171] and not raw[-1]['gaps'] and raw[-1]['page']=='COMBAT_REWARD'
    assert raw[-1]['gold']==result['rows'][-2]['gold'] and raw[-1]['hp']==result['rows'][-2]['hp']
    f=source.step(s,f,111)
    assert len(source.legal(f))>=4 and not f.action_gaps and result['rows'][-1]['skip']
    source.campaign.write(h/'VICTORY_MODEL.json',dict(edition=edition.interface_signature().state_sha256,raw=raw,cards=cards,gold=model_gold,card_menu=source.legal(f),original=source.campaign.sha(h/'RETAIL_VICTORY.json')))
    print(model_gold,cards,source.legal(f),flush=True)
if __name__=='__main__':run()
