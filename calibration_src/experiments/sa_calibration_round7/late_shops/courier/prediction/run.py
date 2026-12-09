"""The original process waits for a prediction digest before it runs each purchase."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import read,write,sha,ROOT
from experiments.neow_transform_two193.random_audit import load_pools
from ...typed_gifts.original import original_types
from .predict import predict
HERE=Path(__file__).parent
def run():
    java=JAR.parent/'jre/bin/java';compiler,=[r for r in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert sha(JAR)==RETAIL and sha(Path(compiler['path']))==compiler['sha256']
    cp=':'.join(map(str,(JAR,JAR.parent/'ModTheSpire.jar',JAR.parent/'mods/CommunicationMod.jar')))
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp);boot=tmp/'HeadlessBoot.java'
        extras=('cards.AbstractCard','cards.CardGroup','cards.green.Strike_Green','core.Settings','helpers.CardLibrary','helpers.ModHelper','map.MapRoomNode','rooms.ShopRoom',
                'core.OverlayMenu','relics.PandorasBox','relics.Courier','helpers.Hitbox','ui.panels.TopPanel','core.CardCrawlGame','metrics.MetricData','audio.SoundMaster',
                'shop.ShopScreen','shop.StorePotion','potions.AbstractPotion','helpers.input.InputHelper','cards.CardGroup','helpers.CardHelper','vfx.FastCardObtainEffect')
        boot.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace('"characters.AbstractPlayer"',','.join('"'+s+'"' for s in dict.fromkeys(extras))+',"characters.AbstractPlayer"'))
        cards,_=load_pools();types=original_types();pool=tmp/'pool';pool.write_text(''.join(f'{k}\t{n}\t{types[n]}\n' for k in ('common','uncommon','rare') for n in cards[k]))
        def check(args):
            o=subprocess.run(args,capture_output=True,text=True,cwd=tmp)
            if o.returncode:raise RuntimeError(o.stderr[-1800:]+o.stdout[-200:])
        check([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,boot,HERE.parents[2]/'neow/RetailBox.java',HERE.parents[1]/'typed_gifts/RetailTypedGifts.java',HERE.parents[1]/'duplicate_potions/RetailShelves.java',HERE/'PredictionShop.java',HERE/'CourierSnapshot.java'])
        check([java,'-cp',f'{tmp}:{cp}','HeadlessBoot',JAR,tmp/'boot'])
        with (tmp/'error').open('w+') as error,subprocess.Popen([java,'-Djava.awt.headless=true','-cp',f"{tmp/'boot'}:{tmp}:{cp}",'PredictionShop',pool],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=error,cwd=tmp) as live:
            evidence=[];remember={}
            for line in live.stdout:
                if line.startswith('R7_COURIER_BEFORE\t'):
                    before=json.loads(line.split('\t',1)[1]);expected=predict(before)
                    label=sha256(json.dumps([before,expected],sort_keys=True).encode()).hexdigest()
                    live.stdin.write(label+'\n');live.stdin.flush()
                elif line.startswith('R7_COURIER_AFTER\t'):
                    committed,item,quoted,gold,card_end,merch_end=json.loads(line.split('\t',1)[1])
                    actual=dict(item=item,price=quoted,gold=gold,game=list(map(int,card_end)),merchant=list(map(int,merch_end)))
                    if committed!=label or actual!=expected:
                        live.kill();raise AssertionError((expected,actual))
                    normal={k:v for k,v in before.items() if k!='global_rng'}
                    group=sha256(json.dumps(normal,sort_keys=True).encode()).hexdigest()
                    remember.setdefault(group,normal);evidence.append(dict(group=group,global_states=before['global_rng'],committed=label,prediction=expected,original=actual))
            if live.wait():error.seek(0);raise RuntimeError(error.read()[-1600:])
    assert len(evidence)==24 and len(remember)==3
    choices={key:sorted({r['original']['item'] for r in evidence if r['group']==key}) for key in remember}
    assert all(len(v)>1 for v in choices.values())
    write(HERE/'RESULT.json',dict(jar=RETAIL,observation='Read actual process-wide RandomXS128 state before ShopScreen.purchaseCard; each original purchase was gated on a separately computed commitment.',
          seed_only_results=choices,same_non_global_inputs=remember,with_process_state_correct=len(evidence),tests=evidence))
if __name__=='__main__':run()
