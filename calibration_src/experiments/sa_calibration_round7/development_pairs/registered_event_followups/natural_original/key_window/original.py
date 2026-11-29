import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ....discovery_mechanics import live
from ....reward_cohort import original as fixture
from ..plan import HERE,io

LOCAL=Path(__file__).resolve().parent


def run(kind):
    follow={'leave':'proceed','discard':'potion discard 0'}[kind];dest=LOCAL/(kind+'.json')
    if dest.exists():raise FileExistsError(dest)
    raw=list(map(json.loads,gzip.open(HERE/'3839-cleared/ACTIONS.jsonl.gz','rt')));g=raw[162]['before']['raw']['game_state']
    assert (g['floor'],g['act'],g['choice_list'])==(9,1,['relic','sapphire_key'])
    held={"Pandora's Box":"PandorasBox","Golden Idol":"GoldenIdol","Potion Belt":"PotionBelt"}
    cfg=dict(seed=str(g['seed']),stats=[g[k] for k in ('current_hp','max_hp','gold','floor','act')],keys=[0,0,0],
             deck=[[c['id'],c['upgrades']] for c in g['deck']],held=[[held[r['id']],r['counter']+1] for r in g['relics']],
             belt=[None if p['id']=='Potion Slot' else p['id'] for p in g['potions']],offers=[['RELIC','BlueCandle'],['KEY',2]],chest=True)
    def stage(root,display):
        (root/'start').write_text(json.dumps(cfg));(root/'plan').write_text(json.dumps(dict(display=display,follow=follow)))
        return ['-Dspire.r7.relicOffer='+str(root/'start'),'-Dspire.r7.keyTimeline='+str(root/'timeline')]
    base=fixture.HERE/'RelicOffer.java';original=base.read_text()
    before='for(int i=0;i<belt.size();i++)if(!belt.get(i).isJsonNull())'
    assert original.count(before)==1
    with TemporaryDirectory() as scratch:
        copy=Path(scratch)/'RelicOffer.java'
        copy.write_text(original.replace(before,'''player.potionSlots=belt.size();player.potions.clear();
        for(int i=0;i<player.potionSlots;i++)player.potions.add(new com.megacrit.cardcrawl.potions.PotionSlot(i));
        '''+before))
        record=live.run(g['seed'],'fish-key-'+kind,[copy,LOCAL/'KeyWindow.java'],LOCAL/'peer.py',stage)
    record.update(registered_source=io.sha(HERE/'3839-cleared/ACTIONS.jsonl.gz'),native_input=163,initial=cfg,
                  parent_fixture=io.sha(base),peer=io.sha(LOCAL/'peer.py'),scope='controlled reward room',follow=follow)
    io.write(dest,record);print(kind,[(x['screen'],x['keys']) for x in record['rows']],flush=True)


if __name__=='__main__':
    for kind in sys.argv[1:]:run(kind)
