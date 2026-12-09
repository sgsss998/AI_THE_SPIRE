import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import JAR,ROOT
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.sa_calibration_round6.reference import sha,read,write
from .verify import HERE
def run():
    c='cards.colorless.Purity';ins=next(v for n,v in dump((c,))[c].items() if n.startswith('use('))
    assert [x.split(': ')[1] for x in ins[5:8]]==['ICONST_0','ICONST_1','ICONST_1'] and any('ExhaustAction.<init>(IZZZ)V' in x for x in ins)
    compiler,=[x for x in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert sha(Path(compiler['path']))==compiler['sha256'];java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        t=Path(tmp);boot=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text();m='"characters.AbstractPlayer"'
        classes=('cards.AbstractCard','cards.CardGroup','cards.green.Neutralize','cards.green.Strike_Green','helpers.CardLibrary','relics.PandorasBox','actions.common.ExhaustAction','actions.AbstractGameAction','screens.select.HandCardSelectScreen')
        (t/'HeadlessBoot.java').write_text(boot.replace(m,','.join(map(json.dumps,classes))+','+m))
        for command in ([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',t,t/'HeadlessBoot.java',HERE.parents[1]/'neow/RetailBox.java',HERE/'RetailEmpty.java'],[java,'-cp',f'{t}:{cp}','HeadlessBoot',JAR,t/'boot'],[java,'-cp',f'{t/"boot"}:{t}:{cp}','RetailEmpty']):
            out=subprocess.run(command,text=True,capture_output=True)
            if out.returncode:raise RuntimeError(out.stderr[-2000:]+out.stdout[-1100:])
    rows=[ln.split('\t')[1:] for ln in out.stdout.splitlines() if ln.startswith('PURITY\t')]
    assert len(rows)==6
    write(HERE/'ORIGINAL.json',dict(jar=sha(JAR),args=ins,source='Original ExhaustAction.update up to actual UI open; draw/render suppressed afterwards.',
        cases=[dict(cap=int(n),hand=int(k),finished=done=='true',hand_visible=on=='true',can_pick_zero=zero=='true',any_number=any_=='true') for n,k,done,on,zero,any_ in rows]))
if __name__=='__main__':run()
