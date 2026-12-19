from pathlib import Path
from collections import Counter
from ..deep_state.gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from experiments.sa_calibration_round6.reference import write
from .session import oracle,game
HERE=Path(__file__).resolve().parent


def run():
    classes=('events.city.CursedTome','events.AbstractEvent','events.AbstractImageEvent','helpers.RelicLibrary','screens.CombatRewardScreen','metrics.MetricData',
             'rewards.RewardItem','relics.Circlet','relics.Necronomicon','relics.Enchiridion','relics.NilrysCodex')
    m=dump((classes[0],'rooms.AbstractRoom',*classes[-3:]));event=m[classes[0]]
    flow=event['buttonEffect(I)V'];draw=event['randomBook()V'];claims=m['rooms.AbstractRoom']['addRelicToRewards(Lcom/megacrit/cardcrawl/relics/AbstractRelic;)V']
    assert any('addRelicToRewards' in x for x in draw) and any('CombatRewardScreen.open' in x for x in draw)
    assert sum('Random.random(I)I' in x for x in draw)==1 and any('ArrayList.add' in x for x in claims)
    assert any('Necronomicurse.<init>' in x for x in m['relics.Necronomicon']['onEquip()V'])
    output=execute(HERE/'RetailTome.java','RetailTome',classes)
    names={'Necronomicon':'NECRONOMICON','Enchiridion':'ENCHIRIDION',"Nilry's Codex":'NILRYS_CODEX','Circlet':'CIRCLET'}
    rows=[]
    for l in output.splitlines():
        if not l.startswith('BOOK\t'):continue
        _,seed,prior,held,name,counter,future=l.split('\t');seed,prior,held,counter,future=map(int,(seed,prior,held,counter,future))
        result,position,nextdraw=oracle().compare(seed,prior,held)
        assert (result,position,nextdraw)==(game.relic_id(names[name]),counter,future),(l,result,position,nextdraw)
        rows.append([seed,prior,held,name,counter,future])
    assert 'CIRCLET\t2' in output
    assert len(rows)==240 and len({r[3] for r in rows})==4
    write(HERE/'RETAIL.json',dict(jar_sha256=RETAIL,cases=len(rows),books=dict(Counter(r[3] for r in rows)),source='Original CursedTome.randomBook and Java RNG; capture displayed reward instead of rendering it.',
        duplicate_circlet_original_counter=2,source_draw=draw,room_reward_constructor=claims,necronomicurse_obtain=m['relics.Necronomicon']['onEquip()V'],rows=rows))
    print('Original RNG, offer and next draw matched',len(rows),'cases',flush=True)
if __name__=='__main__':run()
