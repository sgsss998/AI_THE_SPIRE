"""Start an independent, offscreen original game at a retired discovery seed and replay its route."""
import argparse,hashlib,json,os,signal,shutil,subprocess,tempfile,time
from .independent import predict
from pathlib import Path
from ....background_native import menu_probe,collect_fresh as collect
from ....background_native.offscreen_probe import ROOT as PROJECT,compile_sources,HERE as BACKGROUND,digest
from ....background_native.verify_fresh_offline import config
from experiments.sa_calibration_round6.reference import write
from .route import route,SEED
HERE=Path(__file__).resolve().parent
def launch(destination, *, policy_code=None):
    destination=destination.resolve();destination.mkdir(parents=True,exist_ok=False)
    trace=route()
    write(destination/'ROUTE.json',trace)
    with tempfile.TemporaryDirectory(prefix='r7-natural-courier-',dir='/private/tmp') as temp:
        root=Path(temp);game,args=menu_probe.stage(root)
        collect.initial_profile(game)
        java,props,classes=compile_sources(root,PROJECT/'experiments/ordinary_death193/SeedRoundTrip.java')
        encoded=subprocess.check_output([java,*props,'-cp',classes,'SeedRoundTrip',str(SEED)],text=True).strip().split('=')[1]
        assert encoded
        if policy_code is None:
            shutil.copyfile(HERE/'policy.py',root/'route_policy.py')
        else:
            (root/'route_policy.py').write_text(policy_code)
        source=(BACKGROUND/'fresh_peer.py').read_text();start="if __name__=='__main__':main(Path(sys.argv[1]))"
        assert start in source
        (root/'peer.py').write_text(source.replace('model_free_decision=True','model_free_decision=False').replace(start,"from route_policy import choose as select_action\n"+start))
        shutil.copyfile(BACKGROUND/'hand_wire.py',root/'hand_wire.py')
        jar=HERE/'courier-observer.jar';shutil.copyfile(jar,game/'mods'/jar.name)
        (root/'instructions.json').write_text(json.dumps(dict(**config(),output=str(destination),dev_seed=SEED,dev_display=encoded,route=trace)))
        oracle=destination/'oracle';oracle.mkdir()
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60',
                   '-Dspire.oracle.output='+str(oracle),'-Dr7.courier.trace='+str(destination/'BEFORE.jsonl'),'-Dr7.courier.receipt='+str(destination/'POST.jsonl'),'-Dr7.courier.ack='+str(destination/'ACK')]
        args.append('mods/'+jar.name)
        write(destination/'START.json',dict(seed=SEED,display=encoded,development=True,source='Fresh explicitly seeded offscreen original, no loaded save',observer_sha=digest(jar),template_sha=digest(BACKGROUND/'fresh_peer.py'),peer_sha=digest(root/'peer.py')))
        with (destination/'game.log').open('w') as log:
            proc=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                 env=dict(os.environ,HOME=str(root/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(root/'home')))
            try:
                start=time.monotonic()
                while proc.poll() is None and time.monotonic()-start<600:
                    before_file=destination/'BEFORE.jsonl';ack=destination/'ACK'
                    if before_file.exists() and not ack.exists():
                        before=json.loads(before_file.read_text().strip())
                        forecast=predict(before)
                        digest_value=hashlib.sha256(json.dumps([before,forecast],sort_keys=True).encode()).hexdigest()
                        write(destination/'PREDICTION.json',dict(before=before,predicted=forecast,commitment=digest_value,at=time.time()))
                        ack.write_text(digest_value)
                    if any((destination/n).exists() for n in ('STOP.json','ARRIVED.json','PEER_RESULT.json')):break
                    if (game/'communication_mod_errors.log').exists() and 'Traceback' in (game/'communication_mod_errors.log').read_text(errors='replace'):break
                    time.sleep(.5)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        if (game/'communication_mod_errors.log').exists():shutil.copyfile(game/'communication_mod_errors.log',destination/'peer-errors.log')
    print(str(destination),[p.name for p in destination.glob('*.json')],flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('dest',type=Path);launch(cli.parse_args().dest)
