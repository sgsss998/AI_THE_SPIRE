"""Compare every retained War Paint offer against the original equip method using the exact deck order and RNG."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL
from ... import campaign, returned_shop_and_jaw_thorns as edition
from ...shop_orrery.original import ROOT
from ...shop_range.followup import effects
from ...treasure_claims import sources
from ...event_results.session import deck,TYPES
from ..following_combat.capture import replay
from ..reward_cohort.capture import HERE as COHORT
HERE=Path(__file__).resolve().parent

def run():
    assert campaign.sha(JAR)==RETAIL
    java=JAR.parent/'jre/bin/java'
    cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    compiler,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(compiler['path']))==compiler['sha256']
    with TemporaryDirectory() as temp:
        td=Path(temp)
        def call(args):
            result=subprocess.run(args,cwd=td,capture_output=True,text=True,check=True)
            return result.stdout
        boot=td/'HeadlessBoot.java'
        classes=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','relics.WarPaint','relics.MoltenEgg2',
                 'relics.TinyChest','screens.CombatRewardScreen','vfx.AbstractGameEffect','vfx.cardManip.ShowCardBrieflyEffect')
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+n+'"' for n in classes)+',"characters.AbstractPlayer"'))
        casefile=td/'case'
        call([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',td,boot,sources.HERE.parent/'neow/RetailBox.java',sources.HERE/'RetailEquip.java'])
        call([java,'-cp',f'{td}:{cp}','HeadlessBoot',JAR,td/'boot'])
        cases=[]
        for index in campaign.read(COHORT/'GROUPS.json')['indices']:
            row=campaign.read(COHORT/'cases'/f'{index}.json')
            slot=next((x['slot'] for x in row['underlying'] if x['kind']=='RELIC' and int(x['attributes'][0])==effects.PAINT),None)
            if slot is None:continue
            e,s,f=replay(edition,row['job'],row['actions'])
            env=e._source._env
            before=f.state.vector
            original_deck=deck(before)
            initial=effects.reader().streams(env)[1]
            expected,end=effects.paint(before,initial)
            casefile.write_text('\t'.join(map(str,initial))+'\n'+'\n'.join(f'{TYPES[str(c-1)]}\t{u}' for c,u in original_deck))
            output=call([java,'-Djava.awt.headless=true','-cp',f'{td}/boot:{td}:{cp}','RetailEquip',casefile])
            painted,=[line.split('\t') for line in output.splitlines() if line.startswith('PAINT\t')]
            positions=[int(x) for x in painted[1].split(',') if x]
            assert positions==[j for j,(a,b) in enumerate(zip(original_deck,expected)) if a!=b] and tuple(map(int,painted[2:]))==end
            clone=env.clone()
            legal=clone.is_valid(81+slot)
            advanced=bool(legal and clone.step(81+slot))
            actual=deck(clone.observe()) if advanced else original_deck
            record=dict(index=index,seed=row['job']['seed'],previous_scene=row['previous_scene'],native_slot=slot,model_offer=110+slot in row['public_actions'],
                        ordered_deck=original_deck,rng_before=initial,retail_upgrades=positions,retail_rng_after=end,
                        engine_upgrades=[i for i,(a,b) in enumerate(zip(original_deck,actual)) if a!=b],
                        engine_rng_after=effects.reader().streams(clone)[1],engine_matches=advanced and actual==expected and effects.reader().streams(clone)[1]==end)
            cases.append(record)
            print(index,positions,record['engine_upgrades'],record['engine_matches'],flush=True)
        campaign.write(HERE/'COMPARISON.json',dict(retail=RETAIL,source=campaign.sha(sources.HERE/'RetailEquip.java'),cases=cases))
if __name__=='__main__':run()
