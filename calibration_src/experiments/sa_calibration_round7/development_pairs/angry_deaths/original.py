"""Use the real retail Angry callback and the dying-target branch of ApplyPowerAction."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ...deep_state.fights.original import EXTRA
from .baseline import HERE,campaign,inputs
from ..death_causes import cohort
CLASSES={'Shiv':'tempCards.Shiv','Skewer':'green.Skewer','Riddle With Holes':'green.RiddleWithHoles','Dagger Spray':'green.DaggerSpray',
         'Flying Knee':'green.FlyingKnee','Neutralize':'green.Neutralize','Slice':'green.Slice','Backstab':'green.Backstab','Poisoned Stab':'green.PoisonedStab','Outmaneuver':'green.Outmaneuver'}

def generate():
    rows=[];lines=[]
    for item in inputs():
        i=item['index'];d=campaign.read(HERE/'diagnostics'/f'{i}.json');case=campaign.read(cohort.HERE/'cases'/f'{i}.json')
        h,=d['hits'];c=d['card'];points=[x[1] for x in h['trace']]
        assert h['same'] and points[-1][0]==0
        differences=[old[0]-new[0] for old,new in zip(points,points[1:]) if old[0]>new[0]]
        if d['action']==170:
            assert points[0][4]>=points[0][0] and len(differences)==1
            kinds=['HP_LOSS']
        elif c is None:
            assert case['last_before']['belt'][1]==24 and d['physical_move'] in range(55,60) and len(differences)==1
            kinds=['THORNS']
        elif c=='Outmaneuver':
            assert ['LETTER_OPENER',3] in case['last_before']['relics'] and len(differences)==1
            kinds=['THORNS']
        else:
            assert c in CLASSES
            kinds=['NORMAL']*len(differences)
            if points[0][5]:
                assert c=='Dagger Spray' and len(kinds)==3 and differences[-1]==points[0][5]
                kinds[-1]='HP_LOSS'
        lines.append('\t'.join([str(i),str(points[0][0]),str(points[0][2]),str(points[0][3]),*[f'{t},{n}' for t,n in zip(kinds,differences)]]))
        rows.append(dict(index=i,seed=case['seed'],action=d['action'],source=c or ('Poison' if d['action']==170 else 'Fire Potion'),
                         physical_target=h['slot'],hp_before=points[0][0],str_before=points[0][2],stacks=points[0][3],
                         per_hit_types=kinds,positive_hp_losses= differences,expected=h['strength']))
    return rows,lines

def run():
    rows,lines=generate()
    assert campaign.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java';ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        d=Path(tmp);boot=d/'boot';src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        extra=(*EXTRA,'powers.AngryPower','powers.StrengthPower','powers.CurlUpPower','powers.CorpseExplosionPower','actions.common.ApplyPowerAction',
               'actions.common.DamageAllEnemiesAction','helpers.Hitbox','helpers.ScreenShake','audio.SoundMaster','core.CardCrawlGame','vfx.TintEffect',
               'monsters.exordium.GremlinWarrior','monsters.exordium.GremlinFat')
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join(json.dumps(n) for n in sorted(set(extra)))+','+mark))
        data=d/'input';data.write_text('\n'.join(lines))
        def launch(*args):
            p=subprocess.run([java,*args],text=True,capture_output=True)
            if p.returncode:raise RuntimeError(p.stdout[-500:]+p.stderr[-2400:])
            return p.stdout
        launch('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,campaign.HERE/'deep_state/fights/DisplayOnly.java',campaign.HERE/'neow/RetailBox.java',cohort.HERE/'RetailBlast.java',HERE/'RetailAnger.java')
        for app in ('HeadlessBoot','DisplayOnly'):launch('-cp',f'{d}:{cp}',app,JAR,boot)
        out=launch('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailAnger',data)
    records=[x.split('\t')[1:] for x in out.splitlines() if x.startswith('ANGER\t')]
    assert len(records)==len(rows)
    for row,(idx,strength,applied,cancelled) in zip(rows,records,strict=True):
        assert (row['index'],row['expected'])==(int(idx),int(strength)),(row,idx,strength)
        row.update(retail_strength=int(strength),successful_triggers=int(applied),cancelled_on_death=int(cancelled))
    methods={**{'cards.'+cl:'use' for cl in CLASSES.values()},'powers.AngryPower':'onAttacked','actions.common.ApplyPowerAction':'update',
        'powers.ChokePower':'onUseCard','relics.LetterOpener':'onUseCard','powers.PoisonPower':'atStartOfTurn','actions.unique.PoisonLoseHpAction':'update',
        'actions.unique.SkewerAction':'update','potions.FirePotion':'use','characters.AbstractPlayer':'useCard','core.AbstractCreature':'isDeadOrEscaped'}
    proof={}
    for cls,blocks in dump(tuple(methods)).items():
        code=next(v for k,v in blocks.items() if k.split('(')[0]==methods[cls]);proof[cls+'#'+methods[cls]]=dict(digest=sha256('\n'.join(code).encode()).hexdigest(),actions=[l for l in code if any(x in l for x in ('DamageAction','DamageAllEnemies','DamageType.','LoseHPAction','PoisonLoseHp','SkewerAction','StrengthPower','stackPower','isDeadOrEscaped','UseCardAction.<init>','AbstractCard.use'))])
    campaign.write(HERE/'ORIGINAL.json',dict(retail=RETAIL,rows=rows,sources=proof,scope='Original Angry.onAttacked, StrengthPower.stackPower, ApplyPowerAction.update for dying targets with the physical casualty and uncapped prior Strength. The final hit uses observed positive HP lost, clipped at zero. The source damage type comes from original card, relic or potion mechanics.'))
    print(len(rows),sum(x['successful_triggers'] for x in rows),sum(x['cancelled_on_death'] for x in rows),flush=True)
if __name__=='__main__':run()
