#!/usr/bin/env python3
"""Reuse the audited two-constructor Steam input guard in a NEW isolated copy."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import struct
import zipfile
from native_runtime import ROOT, WORK, GAME, instance, sha, write

OLD = WORK/'AI_THE_SPIRE_实机验证/20261115_SA验收/oracle_work'
ENTRY='com/megacrit/cardcrawl/core/CardCrawlGame.class'
ORIGINAL='dd60a613a6178e08f1a57bcb8d5747e33c21fd49e743b88d76e9d74042803b2a'
PATCHED_CLASS='9ce51b7a95c3188b13269e43f656816768683b706cfe2177bc330c00c74f3c0b'


def pool_end(data):
    count=struct.unpack_from('>H',data,8)[0];pos=10;i=1
    while i<count:
        tag=data[pos];pos+=1
        if tag==1:
            size=struct.unpack_from('>H',data,pos)[0];pos+=2+size
        elif tag in (3,4,9,10,11,12,17,18):pos+=4
        elif tag in (5,6):pos+=8;i+=1
        elif tag in (7,8,16,19,20):pos+=2
        elif tag==15:pos+=3
        else:raise RuntimeError('Unexpected class constant tag')
        i+=1
    return pos,count


def apply(name):
    dest=instance(name);target=dest/'game/desktop-1.0.jar'
    if (dest/'process.json').exists():raise RuntimeError('Cannot patch a launched instance')
    if target.is_symlink() or os.path.samefile(target,GAME/'desktop-1.0.jar'):
        raise RuntimeError('Only an independent copied JAR may be patched')
    if sha(target)!=ORIGINAL or sha(GAME/'desktop-1.0.jar')!=ORIGINAL:
        raise RuntimeError('Original source fingerprint mismatch or guard already applied')
    artifact=OLD/'evidence/CardCrawlGame.patched.class';patched=artifact.read_bytes()
    if sha(artifact)!=PATCHED_CLASS:raise RuntimeError('Historical audited class changed')
    methods=runpy.run_path(str(OLD/'apply_isolated_guard.py'))['method_bytes']
    with zipfile.ZipFile(target) as source:
        before=source.read(ENTRY)
        old_methods,new_methods=methods(before),methods(patched)
        changed=[k for k in old_methods if old_methods[k]!=new_methods[k]]
        if set(old_methods)!=set(new_methods) or changed!=['create()V']:
            raise RuntimeError('Guard modifies methods outside startup create()V')
        end,count=pool_end(before);_,new_count=pool_end(patched)
        if new_count<count or before[10:end]!=patched[10:end]:
            raise RuntimeError('Existing constant-pool entries changed; refuse unreviewed semantics')
        temporary=dest/'game/desktop-1.0.bootstrap-staging.jar'
        if temporary.exists():raise RuntimeError('Previous staging file must be reviewed, not retried')
        with zipfile.ZipFile(temporary,'w') as output:
            output.comment=source.comment
            for info in source.infolist():
                output.writestr(copy.copy(info),patched if info.filename==ENTRY else source.read(info.filename))
        with zipfile.ZipFile(temporary) as output:
            if source.namelist()!=output.namelist():raise RuntimeError('Archive entry set/order changed')
            changed_entries=[n for n in source.namelist() if source.read(n)!=output.read(n)]
            if changed_entries!=[ENTRY]:raise RuntimeError('Unexpected changed archive entries')
    temporary.chmod(0o444);os.replace(temporary,target)
    if sha(GAME/'desktop-1.0.jar')!=ORIGINAL:raise RuntimeError('Installed original unexpectedly changed')
    receipt={'schema':'mac-native-bootstrap-guard-v1','scope':'new isolated copy only; startup Steam keyboard/controller integration',
             'original_sha256':ORIGINAL,'guarded_sha256':sha(target),'patched_class_sha256':PATCHED_CLASS,
             'changed_methods':changed,'changed_entries':changed_entries,'all_other_payloads_identical':True,
             'existing_constant_pool_unchanged':True,'installed_original_unchanged':True,
             'source_artifact':str(artifact),'source_patch_java':str(OLD/'tools/PatchIsolatedSteamInput.java'),
             'source_patch_java_sha256':sha(OLD/'tools/PatchIsolatedSteamInput.java'),
             'expected_replacements':{'SteamUtils':1,'SteamInputHelper':1},
             'historical_replacement_log_sha256':sha(OLD/'evidence/isolated_guard_patch.log'),
             'gameplay_rules_certified_by_this_patch':False,'training_eligible':False}
    write(dest/'bootstrap_guard.json',receipt)
    manifest=json.loads((dest/'target.json').read_text())
    manifest['files']['game/desktop-1.0.jar'].update(sha256=receipt['guarded_sha256'],original_source_sha256=ORIGINAL)
    manifest['bootstrap_guard']={'path':'bootstrap_guard.json','sha256':sha(dest/'bootstrap_guard.json')}
    manifest['gameplay_source']='original local Mac JAR plus exactly audited startup SteamUtils/SteamInputHelper guard'
    write(dest/'target.json',manifest)
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--instance',required=True)
    print(json.dumps(apply(parser.parse_args().instance),ensure_ascii=False))
