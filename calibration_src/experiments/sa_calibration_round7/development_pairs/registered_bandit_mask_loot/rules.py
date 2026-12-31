"""Derive effect groups from actual method ownership and official wire-to-native registry entries."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.common_relic193.pools import core_pools
from ...background_native.offscreen_probe import compile_sources,digest
from ...shop_range.audit import REL
from ..elite_modifiers.paired_orders import POTIONS
from ... import campaign

HERE=Path(__file__).resolve().parent
def generate():
    assert digest(JAR)==RETAIL
    with TemporaryDirectory() as tmp:
        java,props,cp=compile_sources(Path(tmp),HERE/'LootHooks.java')
        out=subprocess.run([java,*props,'-cp',cp,'LootHooks',str(JAR)],check=True,text=True,capture_output=True)
    mapped={'relic':{},'potion':{}}
    for line in out.stdout.splitlines():
        kind,id,name,*owners=line.split('\t')
        if id in mapped[kind]:raise ValueError('Ambiguous original ID: '+id)
        mapped[kind][id]=[name,*owners]
    relics={}
    for wire,name in REL.items():
        id=core_pools()[0].get(name);record=mapped['relic'].get(id)
        if record:relics[str(wire)]=dict(id=id,cls=record[0],hooks=record[1:])
    potions={str(w):dict(id=id,cls=mapped['potion'][id][0],hooks=mapped['potion'][id][1:]) for w,id in POTIONS.items() if id in mapped['potion']}
    methods={}
    for group,prefixes in {'events.city.MaskedBandits':('buttonEffect',), 'relics.RedMask':('atBattleStart','onEquip'), 'characters.AbstractPlayer':('gainGold','obtainPotion'), 'rooms.AbstractRoom':('addPotionToRewards','endBattle'), 'vfx.cardManip.ShowCardAndObtainEffect':('<init>','update'),
                          'dungeons.AbstractDungeon':('rollRarity','getCard('), 'potions.AbstractPotion':('canUse','canDiscard'), 'relics.AbstractRelic':('onGainGold','onObtainCard','onPreviewObtainCard','onMasterDeckChange','changeRareCardRewardChance','changeUncommonCardRewardChance')}.items():
        methods[group]={k:v for k,v in dump((group,))[group].items() if k.startswith(prefixes)}
    campaign.write(HERE/'ORIGINAL_HOOKS.json',dict(game=RETAIL,probe=campaign.sha(HERE/'LootHooks.java'),relics=relics,potions=potions,methods=methods))
    print(len(relics),len(potions),flush=True)
if __name__=='__main__':generate()
