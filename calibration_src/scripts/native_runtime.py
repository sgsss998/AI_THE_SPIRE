#!/usr/bin/env python3
"""Prepare/launch a new Mac-only native audit instance, without restoring personal saves."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT.parent
_DEFAULT_GAME = Path.home() / 'Library/Application Support/Steam/steamapps/common/SlayTheSpire/SlayTheSpire.app/Contents/Resources'
GAME = Path(os.environ.get('SPIRE_NATIVE_GAME_RESOURCES', _DEFAULT_GAME)).expanduser().resolve()
STEAMAPPS = next((parent for parent in GAME.parents if parent.name == 'steamapps'), GAME.parent)
WORKSHOP = Path(os.environ.get('SPIRE_WORKSHOP_CONTENT', STEAMAPPS/'workshop/content/646570'))
V7 = WORK/'AI_THE_SPIRE_验证开发_v7'
E7 = WORK/'AI_THE_SPIRE_实机验证/20261116_SA定向验收'
PROFILE = WORK/'AI_THE_SPIRE_实机验证/20261115_SA验收/next_iteration/live_v6/game_instance'
IDENTIFIER = re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
PREF = re.compile(r'(?:[12]_)?(?:STSPlayer|STSUnlocks|STSUnlockProgress|STSDataTheSilent|STSTips|STSGameplaySettings|STSSound|STSInputSettings|STSInputSettings_Controller|STSSaveSlots|STSSeenCards|STSSeenRelics|STSSeenBosses|STSAchievements)\Z')


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def write(path, value): Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def prop(value): return ''.join('\\u%04x'%ord(c) if ord(c)>126 else '\\\\' if c=='\\' else c for c in str(value))


def parse_bridge_properties(text):
    """The three simple keys used here; reject continuations/duplicates."""
    values={}
    def unescape(value):
        def repl(match):
            token=match.group(0)
            if token.startswith('\\u'):return chr(int(token[2:],16))
            return {'n':'\n','t':'\t','r':'\r','f':'\f'}.get(token[1],token[1])
        return re.sub(r'\\u[0-9a-fA-F]{4}|\\.',repl,value)
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith(('#','!')):continue
        if line.endswith('\\') or '=' not in line:raise RuntimeError('Unsupported bridge property syntax')
        key,value=line.split('=',1);key=unescape(key.strip())
        if key in values:raise RuntimeError('Duplicate bridge property')
        values[key]=unescape(value.strip())
    return values


def expected_bridge_properties(dest):
    return {'verbose':'false','runAtGameStart':'true',
            'command':f'{ROOT/".venv/bin/python"} {dest/"transport_snapshot/scripts/validation_bridge.py"} --output-root {dest/"bridge"}'}


def instance(name):
    if not IDENTIFIER.fullmatch(name): raise ValueError('Simple instance identifier required')
    return ROOT/'native_runtime'/name


def prepare(name):
    dest=instance(name)
    if dest.exists(): raise RuntimeError('Instance already exists; no automatic overwrite/retry')
    preflight=json.loads((ROOT/'reports/NATIVE_TARGET_PREFLIGHT.json').read_text())
    immutable={
        'desktop-1.0.jar':(GAME/'desktop-1.0.jar','dd60a613a6178e08f1a57bcb8d5747e33c21fd49e743b88d76e9d74042803b2a'),
        'ModTheSpire.jar':(WORKSHOP/'1605060445/ModTheSpire.jar','541b5e8a875d2a404a5a6d54f4a6f814284b0cf71acb9245239d9c5ef50ea604'),
        'mods/BaseMod.jar':(WORKSHOP/'1605833019/BaseMod.jar','c3353c10e64c621b723e9fd7d0502dfa796f828b101b68513594a5f5ef83fbaf'),
        'mods/CommunicationMod.jar':(GAME/'mods/CommunicationMod.jar','12b99249eccfd5245ddb0b6b7575e1a1dfba0ce0ed6fad5bd5bbd4a303897ef5'),
    }
    generation=json.loads((E7/'runtime/generations/generation_006/inputs.json').read_text())
    oracle=generation['mods/NativeGameOracle.jar']
    immutable['mods/NativeGameOracle.jar']=(Path(oracle['path']),oracle['sha256'])
    for relative,(source,digest) in immutable.items():
        if sha(source)!=digest: raise RuntimeError('Changed source: '+str(source))
    dest.mkdir(parents=True)
    for directory in ['game/mods','game/preferences','game/betaPreferences','game/saves','game/runs','home','tmp','bridge','native_oracle','transport_snapshot/scripts','transport_snapshot/src/core']:
        (dest/directory).mkdir(parents=True,exist_ok=True)
    records={}
    for relative,(source,digest) in immutable.items():
        target=dest/'game'/relative
        shutil.copy2(source,target)
        target.chmod(0o444)
        records[str(target.relative_to(dest))]={'source':str(source),'sha256':digest}
    (dest/'game/jre').symlink_to(GAME/'jre',target_is_directory=True)
    for rel in ['bin/java','lib/rt.jar','release']:
        source=GAME/'jre'/rel
        records['game/jre/'+rel]={'source':str(source),'sha256':sha(source)}
    # Copy only archived vanilla preferences, never saves/runs or the live profile.
    profiles={}
    for directory in ['preferences','betaPreferences']:
        for source in sorted((PROFILE/directory).iterdir()):
            if source.is_file() and PREF.fullmatch(source.name):
                relative=directory+'/'+source.name
                target=dest/'game'/relative
                shutil.copy2(source,target)
                profiles[relative]={'source':str(source),'source_sha256':sha(source)}
                if source.name.endswith('STSSound'):
                    data=json.loads(target.read_text());data['Master Volume']='0.0';write(target,data)
                elif source.name.endswith('STSGameplaySettings'):
                    data=json.loads(target.read_text());data.update({'Upload Data':'false','Fast Mode':'true','Controller Enabled':'false','LANGUAGE':'ENG'});write(target,data)
                profiles[relative]['initial_sha256']=sha(target)
    (dest/'game/info.displayconfig').write_text('1024\n576\n120\nfalse\nfalse\ntrue\n')
    (dest/'game/build.properties').write_text('distributor=gog\n')
    records['game/build.properties']={'sha256':sha(dest/'game/build.properties')}
    # The four reviewed transport modules are copied byte-for-byte; package
    # initializers are deliberately empty so no old model/config is imported.
    for rel in ['scripts/validation_bridge.py','src/core/action.py','src/core/action_rules.py','src/core/live_transport.py']:
        source=V7/rel;target=dest/'transport_snapshot'/rel
        shutil.copy2(source,target)
        records[str(target.relative_to(dest))]={'source':str(source),'sha256':sha(source)}
    for rel in ['src/__init__.py','src/core/__init__.py','scripts/__init__.py']:
        target=dest/'transport_snapshot'/rel;target.write_text('')
        records[str(target.relative_to(dest))]={'sha256':sha(target),'note':'standalone transport package initializer'}
    declaration={'schema':'spire-isolated-experiment-v1','authorized':True,'personal_save_isolated':True,
                 'scope':'validation','experiment_id':name,'game_cwd':str(dest/'game'),'java_user_home':str(dest/'home'),
                 'authorization_source':str(ROOT/'reports/EXECUTION_SCOPE.md'),'runtime_verified':False}
    write(dest/'bridge/isolation_manifest.json',declaration)
    command=f'{ROOT/".venv/bin/python"} {dest/"transport_snapshot/scripts/validation_bridge.py"} --output-root {dest/"bridge"}'
    for path in [ROOT/'.venv/bin/python',dest/'transport_snapshot/scripts/validation_bridge.py',dest/'bridge']:
        if any(c.isspace() for c in str(path)):raise RuntimeError('Whitespace in CommunicationMod command paths unsupported')
    config=dest/'home/Library/Preferences/ModTheSpire/CommunicationMod/config.properties'
    config.parent.mkdir(parents=True)
    config.write_text('verbose=false\ncommand='+prop(command)+'\nrunAtGameStart=true\n',encoding='ascii')
    records[str(config.relative_to(dest))]={'sha256':sha(config)}
    write(dest/'target.json',{'schema':'mac-native-target-v1','created_utc':now(),'instance':name,
          'upstream_windows_target_unchanged':True,'upstream_target_sha256':preflight['target_sha256'],
          'gameplay_source':'original local Mac JAR; no archived prepatched game JAR reused',
          'files':records,'initial_preferences':profiles,'saves_copied':False,'runs_copied':False,
          'mods_requested':['basemod','CommunicationMod','nativegameoracle'],
          'memory_hooks_enabled':False,'fixture_mod_enabled':False,
          'runtime_verified':False,'native_fidelity_passed':False,'training_eligible':False})
    return {'instance':str(dest),'prepared':True,'launched':False,'immutable_files':len(records)}


def verify(dest):
    target=json.loads((dest/'target.json').read_text())
    for relative,item in target['files'].items():
        if sha(dest/relative)!=item['sha256']: raise RuntimeError('Runtime file changed: '+relative)
    expected_mods={'BaseMod.jar','CommunicationMod.jar','NativeGameOracle.jar'}
    extensions=target.get('extensions',[])
    if type(extensions) is not list or len(extensions)>3:raise RuntimeError('Unreviewed native extension inventory')
    kinds=[]
    for extension in extensions:
        kind=extension.get('kind');kinds.append(kind)
        identities={'settled_state':('settledstateextension','SettledStateExtension.jar'),
                    'native_fixture':('compactnativefixture','CompactNativeFixture.jar'),
                    'hand_input':('compactnativehandinput','CompactNativeHandInput.jar')}
        if kind not in identities or extension.get('modid')!=identities[kind][0]:
            raise RuntimeError('Unreviewed native extension')
        manifest=Path(extension['build_manifest'])
        if not manifest.is_absolute():manifest=dest/manifest
        if sha(manifest)!=extension['build_sha256']:raise RuntimeError('Native extension build manifest changed')
        build=json.loads(manifest.read_text())
        filename=identities[kind][1]
        if build['artifact']['sha256']!=extension['sha256'] or sha(dest/'game/mods'/filename)!=extension['sha256']:
            raise RuntimeError('Native extension artifact differs from its build')
        expected_mods.add(filename)
    if len(kinds)!=len(set(kinds)):raise RuntimeError('Duplicate native extension kind')
    if 'hand_input' in kinds and 'settled_state' not in kinds:
        raise RuntimeError('Hand input requires the reviewed settlement boundary')
    if 'native_fixture' in kinds:
        config=dest/'fixture_config.json';reserved=dest/'fixture_reservation.json'
        r=json.loads(reserved.read_text());c=json.loads(config.read_text())
        if (r.get('schema')!='compact-native-fixture-reservation-v1' or r.get('status')!='reserved'
                or r.get('budget_kind')!='fixture_initialization' or r.get('budget_limit')!=256
                or r.get('config_sha256')!=sha(config) or r.get('launch_id')!=target.get('reserved_launch_id')
                or r.get('initialization_id')!=c.get('initialization_id') or r.get('case_id')!=c.get('case_id')):
            raise RuntimeError('Fixture launch/reservation/config binding differs')
        ledger=json.loads((ROOT/'reports/NATIVE_FIXTURE_BUDGET.json').read_text())
        matching=[item for item in ledger['reservations'] if item.get('reservation_id')==r['reservation_id']]
        if len(matching)!=1 or any(matching[0].get(k)!=v for k,v in r.items()):
            raise RuntimeError('Fixture has no matching authoritative budget reservation')
        inherited=json.loads((E7/'case_ledger.json').read_text())
        charged=sum(item.get('budget_charge',1) for item in inherited['initializations'])
        if charged+len(ledger['reservations'])>inherited['fixture_initialization_limit']:
            raise RuntimeError('Native fixture budget exceeded')
    if target['mods_requested']!=['basemod','CommunicationMod','nativegameoracle']+[e['modid'] for e in extensions]:
        raise RuntimeError('Native mod order differs from declared inputs')
    if {p.name for p in (dest/'game/mods').glob('*.jar')}!=expected_mods:
        raise RuntimeError('Unexpected isolated mods')
    if (dest/'game/saves').exists() and any((dest/'game/saves').iterdir()):
        raise RuntimeError('Expected empty isolated save directory before launch')
    return target


def launch(name):
    if __package__:
        from .native_hand_profile import configured_launch
    else:
        from native_hand_profile import configured_launch
    dest = instance(name)
    with configured_launch(dest, verify):
        return _launch(dest)


def _launch(dest):
    target=verify(dest)
    if (dest/'process.json').exists(): raise RuntimeError('Instance has already been launched; no automatic restart')
    launch_id=target.get('reserved_launch_id',str(uuid.uuid4()))
    if str(uuid.UUID(launch_id))!=launch_id:raise RuntimeError('Noncanonical launch ID')
    argv=[str(dest/'game/jre/bin/java'),'-Xmx2G',f'-Duser.home={dest/"home"}',f'-Djava.io.tmpdir={dest/"tmp"}',
          f'-Dspire.oracle.launch_id={launch_id}','-Dspire.oracle.capture.enable=true','-Dspire.oracle.enable=true',
          f'-Dspire.oracle.dir={dest/"native_oracle"}','-jar','ModTheSpire.jar','--skip-launcher','--mods',','.join(target['mods_requested'])]
    if any(e['kind']=='settled_state' for e in target.get('extensions',[])):
        argv.insert(1,'-Dspire.settledstate.enable=true')
    if any(e['kind']=='hand_input' for e in target.get('extensions',[])):
        argv.insert(1,'-Dspire.handinput.enable=true')
    if any(e['kind']=='native_fixture' for e in target.get('extensions',[])):
        argv[1:1]=['-Dspire.nativefixture.enable=true',f'-Dspire.nativefixture.root={dest}',
                   f'-Dspire.nativefixture.config={dest/"fixture_config.json"}',
                   f'-Dspire.nativefixture.config_sha256={sha(dest/"fixture_config.json")}',
                   f'-Dspire.nativefixture.reservation_sha256={sha(dest/"fixture_reservation.json")}']
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',SPIRE_VALIDATION_LAUNCH_ID=launch_id)
    env['JAVA_TOOL_OPTIONS']=f'-Duser.home="{dest/"home"}" -Djava.io.tmpdir="{dest/"tmp"}"'
    with (dest/'launch.log').open('xb',buffering=0) as log:
        process=subprocess.Popen(argv,cwd=dest/'game',env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        info={'pid':process.pid,'launch_id':launch_id,'argv':argv,'cwd':str(dest/'game'),'started_utc':now(),
              'natural_run_started':False,'target_sha256':sha(dest/'target.json')}
        write(dest/'process.json',info);print(json.dumps(info,ensure_ascii=False),flush=True)
        try:
            code=process.wait()
        except KeyboardInterrupt:
            process.terminate()
            try:code=process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();code=process.wait()
        write(dest/'process_exit.json',{'pid':process.pid,'returncode':code,'finished_utc':now()})
        return code


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['prepare','verify','launch'])
    parser.add_argument('--instance',required=True)
    args=parser.parse_args()
    if args.operation=='prepare': print(json.dumps(prepare(args.instance),ensure_ascii=False))
    elif args.operation=='verify': print(json.dumps({'verified':bool(verify(instance(args.instance))),'launched':False}))
    else:raise SystemExit(launch(args.instance))
