"""Start one isolated offscreen copy of the signed game and archive the observed decisions."""
import gzip,json,os,shutil,signal,subprocess,tempfile,time,zipfile
from pathlib import Path
from experiments.sa_calibration_round7.background_native.menu_probe import stage
from experiments.sa_calibration_round7.background_native.collect_fresh import initial_profile
from experiments.sa_calibration_round7.background_native.offscreen_probe import compile_sources,digest,ROOT,R6
HERE=Path(__file__).resolve().parent

def run(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='r7-awakened-offscreen-',dir='/private/tmp') as tmp:
        tmp=Path(tmp);game,args=stage(tmp);initial_profile(game)
        java,props,cp=compile_sources(tmp,(HERE if (HERE/'FixtureAwakened.java').is_file() else HERE.parent/'gate')/'FixtureAwakened.java',ROOT/'experiments/ordinary_death193/SeedRoundTrip.java')
        source,display,again=subprocess.run([java,*props,'-cp',cp,'SeedRoundTrip','35'],check=True,capture_output=True,text=True).stdout.strip().split('=')
        assert source==again=='35';(tmp/'seed').write_text(display)
        meta=dict(modid='r7AwakenedControlled',name='Controlled Awakened One fight',version='1.0.0',author_list=['R7'],description='Initialize the test fight before the first native decision',sts_version='12-18-2022',mts_version='3.30.3',dependencies=['basemod'])
        with zipfile.ZipFile(game/'mods/Awakened.jar','w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));cl=tmp/'r7/awakened/FixtureAwakened.class';z.write(cl,cl.relative_to(tmp))
        shutil.copyfile(HERE/'peer.py',tmp/'peer.py')
        args[1:1]=['-Dspire.offscreen.pixelDivisor=4','-Dspire.offscreen.rasterEvery=60','-Dspire.offscreen.fixedClockHz=60'];args.append('mods/Awakened.jar')
        result={};start=time.monotonic()
        with (tmp/'log').open('w') as log:
            p=subprocess.Popen(args,cwd=game,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,HOME=str(tmp/'home'),JAVA_TOOL_OPTIONS='-Djava.awt.headless=true -Dapple.awt.UIElement=true -Duser.home='+str(tmp/'home')))
            try:
                while p.poll() is None and time.monotonic()-start<145:
                    if (tmp/'state').exists():
                        result=json.loads((tmp/'state').read_text())
                        if result['status']!='running':break
                    time.sleep(.3)
            finally:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(4)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
        if result.get('status')!='settled':
            (Path('/private/tmp')/'r7-awakened-diagnostic').write_text(json.dumps(result)+'\n'+(tmp/'log').read_text(errors='replace')[-18000:]);raise RuntimeError((result.get('last'),len(result.get('rows',[]))))
        with output.open('xb') as out:
            out.write(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
        print('Original decisions',len(result['rows']),digest(output))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',choices=('gate','survivor','beyond'))
    parser.add_argument('--output',required=True,type=Path,help='New capture path. Existing files are never overwritten.')
    ns=parser.parse_args();HERE=HERE/ns.case;run(ns.output)
