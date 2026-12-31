from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import write,sha,read
from ..shop_orrery.original import ROOT
from ..event_results.session import TYPES,deck
from . import sources

def run():
    assert sha(JAR)==RETAIL
    ancient=sources.HERE.parents[1]/'treasure_reward_640'
    chests=read(ancient/'RULES.json');assert chests['retail_jar']==RETAIL
    assert 'relicLink' in str(chests) and 'hasSapphireKey' in str(chests)
    names=('AbstractRelic','WarPaint','MoltenEgg2','BagOfMarbles','TinyChest','BronzeScales','WhiteBeast','Mango','Strawberry')
    methods=dump(tuple('relics.'+k for k in names))
    witnesses={n:methods['relics.'+n].get('onEquip()V') for n in names}
    assert witnesses['AbstractRelic']==['0: RETURN'] and all(witnesses[n] is None for n in ('BronzeScales','BagOfMarbles','WhiteBeast'))
    for n,k in [('Mango',14),('Strawberry',7)]:
        assert any(f'BIPUSH {k}' in l for l in witnesses[n]) and any('increaseMaxHp' in l for l in witnesses[n])
    p,r=next((p,r) for p,r in sources.runs() if r['seed']==8292781038578945733)
    e,s,f=sources.to(sources.old,r['seed'],r['actions']);env=e._source._env;before=f.state.vector;initial=sources.fx.reader().streams(env)[1]
    cards=deck(before);expected,post=sources.fx.paint(before,initial)
    positions=[j for j,(a,b) in enumerate(zip(cards,expected)) if a!=b]
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    compiler,=[row for row in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in row['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    with TemporaryDirectory() as tmp:
        td=Path(tmp);boot=td/'HeadlessBoot.java';case=td/'case'
        names=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','relics.WarPaint','relics.MoltenEgg2','relics.TinyChest','screens.CombatRewardScreen','vfx.AbstractGameEffect','vfx.cardManip.ShowCardBrieflyEffect')
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+n+'"' for n in names)+',"characters.AbstractPlayer"'))
        case.write_text('\t'.join(map(str,initial))+'\n'+'\n'.join(f'{TYPES[str(c-1)]}\t{n}' for c,n in cards))
        def call(args):
            res=subprocess.run(args,cwd=td,text=True,capture_output=True)
            if res.returncode:raise RuntimeError(res.stderr[-1800:]+res.stdout[-300:])
            return res.stdout
        call([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,boot,sources.HERE.parent/'neow/RetailBox.java',sources.HERE/'RetailEquip.java'])
        call([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        out=call([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailEquip',case]).splitlines()
    data={v[0]:v[1:] for l in out if (v:=l.split('\t'))[0] in ('TINY','PAINT','PICK','PREVIEW')}
    assert data['PAINT']==[','.join(map(str,positions)),*map(str,post)] and data['PICK']==['1'] and data['PREVIEW']==['1','0','0'] and data['TINY']==['0']
    return dict(game=RETAIL,historical_chest_rules=sha(ancient/'RULES.json'),historical_original_captures=sha(ancient/'ORIGINAL.json'),
                executed=data,paint=dict(seed=r['seed'],prefix=len(r['actions']),before=cards,rng=initial,expected_positions=positions,after_rng=post),
                equip_methods=witnesses,egg_hooks={k:v for k,v in methods['relics.MoltenEgg2'].items() if k.startswith(('onObtain','onPreview'))})
if __name__=='__main__':write(sources.HERE/'ORIGINAL.json',run())
