#!/usr/bin/env python3
"""Attach the reviewed addon only to an unlaunched isolated copy."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile
from native_runtime import ROOT,instance,sha,write,verify


def attach(dest):
    if (dest/'process.json').exists():raise RuntimeError('Cannot change a launched native instance')
    target=verify(dest)
    if target.get('extensions'):raise RuntimeError('Native extension already attached')
    manifest=ROOT/'native_settled_state_work/BUILD.json';build=json.loads(manifest.read_text())
    source=manifest.parent/build['artifact']['path']
    if sha(source)!=build['artifact']['sha256']:raise RuntimeError('Addon artifact changed')
    for relative,digest in build['sources'].items():
        if sha(manifest.parent/relative)!=digest:raise RuntimeError('Addon source changed: '+relative)
    for relative,digest in build['inputs'].items():
        if sha(dest/'game'/relative)!=digest:raise RuntimeError('Addon target input differs: '+relative)
    with zipfile.ZipFile(source) as archive:descriptor=json.loads(archive.read('ModTheSpire.json'))
    if descriptor['modid']!='settledstateextension' or descriptor['version']!='0.1.0':
        raise RuntimeError('Unexpected addon identity/version')
    local=dest/'game/mods/SettledStateExtension.jar'
    if local.exists():raise RuntimeError('Addon destination already exists')
    shutil.copy2(source,local);local.chmod(0o444)
    archive=dest/'input_manifests';archive.mkdir(exist_ok=True)
    pinned=archive/'settled_state_BUILD.json';shutil.copy2(manifest,pinned)
    target['files'][str(pinned.relative_to(dest))]={'source':str(manifest),'sha256':sha(pinned)}
    target['files'][str(local.relative_to(dest))]={'source':str(source),'sha256':sha(local)}
    target['mods_requested'].append(descriptor['modid'])
    target['extensions']=[{'kind':'settled_state','modid':descriptor['modid'],'version':descriptor['version'],
                          'build_manifest':str(pinned.relative_to(dest)),'build_sha256':sha(pinned),'sha256':sha(local)}]
    target['expected_loaded_mods']=['- basemod (5.56.0)','- CommunicationMod (1.2.1)',
                                   '- nativegameoracle (0.8.0)','- settledstateextension (0.1.0)']
    target['settled_state_training_eligible']=False
    write(dest/'target.json',target);verify(dest)
    return {'attached':True,'instance':dest.name,'artifact_sha256':sha(local),'game_started':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--instance',required=True)
    print(json.dumps(attach(instance(parser.parse_args().instance))))
