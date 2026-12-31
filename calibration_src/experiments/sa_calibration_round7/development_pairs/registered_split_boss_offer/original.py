"""Restore the checked Slime Boss combat entities and act through the four genuine choices."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from functools import lru_cache
from ..registered_battle_offer_belt import original as observer
from ..registered_selection_controls import source as inventory
from ..registered_hand_bottle_rules import original as basic
from ..registered_three_shapes.position import read as physical
from ...ordinary_pairs.brew.session import reader as potion_rng
from ..registered_setup_optional import original as fixture
from . import source

@lru_cache
def position():
    doc,rows=source.read();e,s,f=source.replay(source.base,259);b=inventory.snapshot(e,f);g=rows[259]['before']['raw']['game_state']
    belt=[p['id'] if p['id']!='Potion Slot' else None for p in g['potions']]
    cfg=basic.inputs(dict(before=b,index=18,job={'seed':doc['seed']},menu={'belt':belt,'floor':g['floor']},action=70),'dropped')
    cfg.update(boss='Slime Boss',room='BOSS',potion_rng=list(potion_rng().stream(e._source._env)))
    hidden=physical(e);cfg.update(card_rng=hidden['card'],shuffle_rng=hidden['shuffle'])
    for j,actor in enumerate(g['combat_state']['monsters']):
        if actor['id'] in ('SpikeSlime_L','AcidSlime_L'):
            split=[v for v in actor['powers'] if v['id']=='Split'];assert len(split)==1 and split[0]['amount']==-1
            cfg['actors'][j]=dict(cfg['actors'][j],powers=dict(cfg['actors'][j]['powers'],SPLIT=-1))
        if actor['id']=='SlimeBoss':
            assert j==1 and actor['is_gone'] and not actor['powers'] and actor['current_hp']==0
            cfg['actors'][j]=dict(b['rows']['rows'][j],id='SLIME_BOSS',hp=0,max=actor['max_hp'],powers={})
    return cfg

def run(choice):
    p=source.HERE/f'RETAIL_SPLIT_{choice}.json'
    if p.exists():return
    cfg=dict(position(),commands=['potion use 0','skipoffer' if choice==3 else 'offer '+str(choice),'stop'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root),'-Dspire.settledstate.enable=true']
    room=observer.room().replace('case "RED_LOUSE":','case "SLIME_BOSS":return new SlimeBoss();case "RED_LOUSE":')
    room=room.replace('case "THIEVERY":','case "SPLIT":return new SplitPower(owner);case "THIEVERY":')
    if 'case "FRAIL":' not in room:room=room.replace('case "THIEVERY":','case "FRAIL":return new FrailPower(owner,amount,false);case "THIEVERY":')
    with TemporaryDirectory() as tmp:
        d=Path(tmp);j=d/'CurlRoom.java';j.write_text(room);eye=d/'FixtureHand.java';eye.write_text(observer.witness());driver=d/'peer.py';driver.write_text(observer.driver())
        r=fixture.live.run(cfg['seed'],'original-split-boss-power-intrinsic-'+str(choice),[j,eye,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java'],driver,prepare)
        r['peer']=source.files.sha(driver)
    r.pop('last',None);r.update(cfg=cfg,choice=choice,original_sha=source.files.sha(source.NATIVE/'ACTIONS.jsonl'));source.files.write(p,r);print(choice,[z['command'] for z in r['rows']],flush=True)
if __name__=='__main__':
    for k in range(4):run(k)
