import gzip,json,shutil,subprocess,sys,time,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....background_native import collect_fresh as collect,development_start,known_probe
from ....background_native.offscreen_probe import ROOT,digest,compile_sources
from .plan import HERE,io,build
from .driver import respond


def stage(root):
    game,args=collect.menu_probe.stage(root)
    peer=(collect.HERE/'fresh_peer.py').read_text()
    key="and (ui,aid)!=('SHOP_SCREEN',178)"
    assert peer.count(key)==1
    # Discovery policies may repeatedly reopen a card reward after a witnessed skip
    # or reverse their last grid choice. The controller bounds these by the signed input count.
    registered="and reason!='registered development policy action'"
    (root/'original_peer.py').write_text(peer.replace(key,"and (ui,aid) not in (('SHOP_SCREEN',178),('SHOP_ROOM',110)) "+registered))
    compile_sources(root,HERE/'RetailHand.java')
    with zipfile.ZipFile(game/'mods/R7FishInput.jar','w') as jar:
        jar.writestr('ModTheSpire.json',json.dumps(dict(modid='r7fishhand',name='Physical hand input',version='1.0.0',author_list=['R7'],
            description='Original native hand click input',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod','CommunicationMod'])))
        for f in (root/'r7').rglob('*.class'):jar.write(f,f.relative_to(root))
    args.append('mods/R7FishInput.jar')
    return game,args


def run(index,tag):
    dest,plan=build(index,tag);seed=plan['seed']
    archive=development_start.HERE/'development/random10';freeze=archive/'development-edition.json';inventory=archive/'prior-seeds.json'
    with TemporaryDirectory(prefix='r7-fish-route-',dir='/private/tmp') as temp:
        root=Path(temp);out=root/'data';out.mkdir();staging=root/'source';staging.mkdir()
        shutil.copyfile(HERE/'peer.py',staging/'fresh_peer.py');shutil.copyfile(collect.HERE/'hand_wire.py',staging/'hand_wire.py')
        label=f'big-fish-historical-{index}';decl=dict(freeze=str(freeze),seed_inventory=str(inventory),freeze_sha256=digest(freeze),
            seed_inventory_sha256=digest(inventory),seed_argument='registered development seed',development_archive=label,launch_id=str(uuid4()),begun=time.time())
        def display(r,name):
            java,props,cp=compile_sources(r,ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
            a,b,c=subprocess.check_output([java,*props,'-cp',cp,'SeedRoundTrip',str(seed)],text=True).strip().split('=')
            assert int(a)==int(c)==seed;return b
        base=bind(collect.collect_owned,HERE=staging,menu_probe=SimpleNamespace(stage=stage))
        ex=out/'exchange';ex.mkdir();stop=Event();status='collector_error';error=None
        with patch.dict(known_probe.ARCHIVES,{label:(0,seed,io.sha(dest/'PLAN.json'))}),patch.object(known_probe,'instructions',display):
            with ThreadPoolExecutor(max_workers=1) as executor:
                work=executor.submit(respond,ex,plan,stop)
                try:status=base(out,decl)
                except Exception as err:error=repr(err)
                finally:stop.set()
                try:work.result()
                except Exception as err:error=repr(err)
        native=list((out/'native_oracle').rglob('native_oracle.jsonl'));logs={}
        for f in [out/x for x in ('ACTIONS.jsonl','wire.jsonl','packets.jsonl')]+native:
            if f.is_file():
                target=dest/(f.name+'.gz');target.write_bytes(gzip.compress(f.read_bytes(),mtime=0));logs[target.name]=digest(target)
        report=io.read(out/'PEER_RESULT.json') if (out/'PEER_RESULT.json').exists() else dict(status=status)
        if error:report['collector_error']=error
        poses=io.read(out/'ALIGNMENT.json') if (out/'ALIGNMENT.json').exists() else []
        io.write(dest/'ALIGNMENT.json',poses)
        rec=[json.loads(x) for x in (out/'ACTIONS.jsonl').read_text().splitlines()] if (out/'ACTIONS.jsonl').exists() else []
        rawsets=[]
        for i,row in enumerate(rec):
            packet=io.read(ex/f'request-{i}');rawsets.append(dict(commands=packet['commands'],packet=packet['snapshot']['raw_hash'],index=i+1))
            assert rawsets[-1]['packet']==row['before']['raw_hash']
        source=dest/'CONTROLS.json.gz';source.write_bytes(gzip.compress(json.dumps(rawsets,separators=(',',':')).encode(),mtime=0));logs[source.name]=digest(source)
        report.update(original_launch=decl['launch_id'],seed=seed,files=logs,source=decl.get('original_game'),renderer=decl.get('offscreen_game'),
            plan=digest(dest/'PLAN.json'),alignment=digest(dest/'ALIGNMENT.json'),inputs=len(rec),
            model_steps=sum(v['kind']=='registered' for v in poses[:len(rec)]),extra=sum(v['kind']=='presentation' for v in poses[:len(rec)]))
        if rec:
            last=rec[-1]['after']['raw']['game_state'];report.update(floor=last['floor'],hp=last['current_hp'],screen=last['screen_type'])
        io.write(dest/'RESULT.json',report);print(index,tag,report['status'],report['inputs'],report['model_steps'],report.get('collector_error'),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
