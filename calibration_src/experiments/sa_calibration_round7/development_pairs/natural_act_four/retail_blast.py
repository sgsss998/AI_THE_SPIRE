"""Run the original Corpse Explosion callback, its queued action and actual monster damage."""
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import subprocess
from . import arena
from ..death_causes import original as retail

def run():
    campaign=retail.campaign
    source=campaign.read(arena.HERE/'CULTIST_BLAST_BRANCHES.json')
    cases=source['blasts']
    assert cases and campaign.sha(retail.JAR)==retail.RETAIL
    ecj,=[x for x in campaign.read(retail.ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    java=retail.JAR.parent/'jre/bin/java';cp=f"{retail.JAR}:{retail.JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        directory=Path(tmp);boot=directory/'boot';mark='"characters.AbstractPlayer"'
        source_java=directory/'HeadlessBoot.java'
        extras=(*retail.EXTRA,'screens.stats.StatsScreen','powers.CurlUpPower','powers.CorpseExplosionPower','actions.common.DamageAllEnemiesAction','helpers.Hitbox','helpers.ScreenShake','audio.SoundMaster','core.CardCrawlGame','vfx.TintEffect','monsters.exordium.Cultist','monsters.beyond.AwakenedOne','monsters.exordium.LouseDefensive','monsters.exordium.AcidSlime_S','monsters.exordium.SpikeSlime_M',*('vfx.combat.'+name for name in ('StrikeEffect','HbBlockBrokenEffect','BlockedWordEffect','FlashAtkImgEffect')))
        source_java.write_text((retail.ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join(map(json.dumps,extras))+','+mark))
        def launch(*args):
            result=subprocess.run([java,*args],text=True,cwd=directory,capture_output=True)
            if result.returncode:raise RuntimeError(result.stderr[-2200:]+result.stdout[-300:])
            return result.stdout
        harness=directory/'RetailBlast.java'
        harness.write_text((retail.HERE/'RetailBlast.java').read_text().replace('m.powers=new ArrayList<>();m.isDying', 'set(m,"state",RetailBox.shell(com.esotericsoftware.spine.AnimationState.class));m.powers=new ArrayList<>();m.isDying'))
        launch('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',directory,source_java,harness,arena.HERE/'SkipCareerCounter.java',retail.HERE/'Display.java',campaign.HERE/'deep_state/fights/DisplayOnly.java',campaign.HERE/'neow/RetailBox.java')
        for tool in ('HeadlessBoot','DisplayOnly','Display','SkipCareerCounter'):launch('-cp',f'{directory}:{cp}',tool,retail.JAR,boot)
        data=directory/'input'
        data.write_text('\n'.join('\t'.join([str(i),str(r['victim']),str(r['stacks'])]+[','.join(map(str,m)) for m in r['input']]) for i,r in enumerate(cases)))
        output=launch('-Djava.awt.headless=true','-cp',f'{boot}:{directory}:{cp}','RetailBlast',data)
    (arena.HERE/'CULTIST_BLAST_RETAIL.tsv').write_text(output)
    rows=[x.split('\t') for x in output.splitlines() if x.startswith('BLAST\t')]
    assert len(rows)==len(cases)
    for r,(_,_,mat,*physical) in zip(cases,rows,strict=True):
        r['retail_matrix']=json.loads(mat);r['retail_hp_block']=[list(map(int,s.split(','))) for s in physical]
        assert r['retail_matrix']==[r['stacks']*r['input'][r['victim']][2]]*3
        assert r['retail_hp_block']==r['with_blast'],r
    arena.write(arena.HERE/'CULTIST_BLAST_ORIGINAL.json',dict(retail=retail.RETAIL,kind='Original onDeath, DamageAllEnemiesAction and monster damage on the natural roster. The isolated process omits animation, sound and the career profile kill counter.',cases=cases))
if __name__=='__main__':run()
