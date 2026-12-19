"""Replay original death and all-enemies damage methods against the captured independent survivor HP/block."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess,json
from experiments.common_relic193.pools import ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from ...deep_state.fights.original import EXTRA
from ...death_family.verify import CLASSES
from ..following_combat.capture import replay
from . import cohort,blast
from ... import campaign
HERE=cohort.HERE
TYPES={**CLASSES,'MYSTIC':'city.Healer','CENTURION':'city.Centurion','FUNGI_BEAST':'exordium.FungiBeast','EXPLODER':'beyond.Exploder'}
def inputs():
    rows=[];lines=[]
    for case in campaign.read(HERE/'GROUPS.json')['groups']['corpse_explosion']:
        i=case['index'];r=campaign.read(HERE/'cases'/f'{i}.json')
        e,s,f=replay(cohort.version,r['job'],r['prefix'][:-1]);env=e._source._env;control=env.clone()
        a=r['last_action'];move=next(b.simulator_id for b in e._raw.bindings if b.policy_id==a)
        source=r['last_before']['rows']['rows'];now=r['last_after']['rows']['rows']
        idx,=[j for j,(o,z) in enumerate(zip(source,now)) if o['hp'] and not z['hp'] and o['powers'].get('CORPSE_EXPLOSION')]
        stacks=source[idx]['powers']['CORPSE_EXPLOSION'];blast.counter().without_blast(env,control,idx,stacks);assert control.step(move)
        cf=blast.battle.r3.ordinary.rows(tuple(control.observe()));turn=control.observe()[902]>f.state.vector[902]
        specs=[]
        for j,(o,z,c) in enumerate(zip(source,now,cf)):
            defence=o['block'] if turn and j>idx else int(c[3])
            specs.append([TYPES[o['id']],int(c[1]),o['max'],defence])
        rows.append(dict(index=i,seed=r['seed'],victim=idx,stacks=stacks,turn_advanced=bool(turn),input=specs,
                         observed_terminal_hp_and_block=[(z['hp'],z['block']) for z in now],without_blast_hp_and_block=[(int(c[1]),int(c[3])) for c in cf[:len(source)]]))
        lines.append('\t'.join([str(i),str(idx),str(stacks)]+[','.join(map(str,spec)) for spec in specs]))
    campaign.write(HERE/'INDEPENDENT.json',rows);return rows,lines
def launch():
    rows,lines=inputs() if not (HERE/'INDEPENDENT.json').exists() else (campaign.read(HERE/'INDEPENDENT.json'),None)
    if lines is None:lines=['\t'.join([str(r['index']),str(r['victim']),str(r['stacks'])]+[','.join(map(str,spec)) for spec in r['input']]) for r in rows]
    assert campaign.sha(JAR)==RETAIL
    ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as temp:
        d=Path(temp);boot=d/'boot';src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        extra=(*EXTRA,'powers.CurlUpPower','powers.CorpseExplosionPower','actions.common.DamageAllEnemiesAction','helpers.Hitbox','helpers.ScreenShake','audio.SoundMaster','core.CardCrawlGame','vfx.TintEffect',*('monsters.'+x for x in {m[0] for r in rows for m in r['input']}),*('vfx.combat.'+n for n in ('StrikeEffect','HbBlockBrokenEffect','BlockedWordEffect','FlashAtkImgEffect')))
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join('"'+n+'"' for n in extra)+','+mark))
        def do(*args):
            proc=subprocess.run([java,*args],cwd=d,capture_output=True,text=True)
            if proc.returncode:raise RuntimeError(proc.stdout[-600:]+proc.stderr[-1800:])
            return proc.stdout
        do('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,HERE/'RetailBlast.java',HERE/'Display.java',campaign.HERE/'deep_state/fights/DisplayOnly.java',campaign.HERE/'neow/RetailBox.java')
        for tool in ('HeadlessBoot','DisplayOnly','Display'):do('-cp',f'{d}:{cp}',tool,JAR,boot)
        data=d/'cases.tsv';data.write_text('\n'.join(lines)+'\n')
        output=do('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailBlast',data)
    stack=[list(map(int,l.split('\t')[1:])) for l in output.splitlines() if l.startswith('STACK\t')]
    assert stack==[[1,12,73,0],[2,24,61,0]]
    curl=[l.split('\t')[1:] for l in output.splitlines() if l.startswith('CURL\t')]
    assert len(curl)==12
    for kind,hit,passed,block in curl:
        assert int(hit)==int(passed) and int(block)==(10 if kind=='NORMAL' and 0<int(hit)<6 else 0)
    got=[l.split('\t') for l in output.splitlines() if l.startswith('BLAST\t')]
    assert len(got)==len(rows)==29
    for row,(_,idx,matrix,*health) in zip(rows,got,strict=True):
        assert int(idx)==row['index'];row['retail_matrix']=json.loads(matrix)
        row['retail_hp_block']=[list(map(int,s.split(','))) for s in health]
        assert row['retail_matrix']==[row['input'][row['victim']][2]*row['stacks']]*len(health)
        for j,((hp,shield),ending) in enumerate(zip(row['retail_hp_block'],row['observed_terminal_hp_and_block'])):
            assert hp==ending[0],(idx,j,hp,ending)
            if not row['turn_advanced'] or j<=row['victim']:assert shield==ending[1],(idx,j,shield,ending)
    campaign.write(HERE/'ORIGINAL.json',dict(retail_sha256=RETAIL,cases=rows,curl=curl,stack=stack,scope='Directed retail entity-level onDeath, DamageAllEnemiesAction and real monster damage on the physical roster. Surviving HP/block at blast is isolated with an independent control replay. Other effects of an entire turn remain in the simulator comparison.'))
if __name__=='__main__':launch()
