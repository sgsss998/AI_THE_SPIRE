"""Operate the real potion on a restored reward screen. Starting offers are fixture inputs."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from ..discovery_mechanics import live
from ..reward_cohort import original as fixture
from .source import HERE, campaign, loot, native_class

def java():
    text=(fixture.HERE/'RelicOffer.java').read_text()
    text=text.replace('    static String previousKeys;', '    static String previousKeys; static String lastPotion;')
    start=text.index('        boolean chest=')
    end=text.index('        Keys.Postfix();\n    }\n    @SpirePatch',start)
    text=text[:start]+(HERE/'RestoreRewards.inc').read_text()+text[end:]
    key='            if(value.equals(previousKeys))return;'
    if text.count(key)!=1:
        raise ValueError('Original reward fixture has changed')
    return text.replace(key, (HERE/'RecordPotion.inc').read_text()+'\n'+key)

def run(i,branch):
    casefile=HERE/'cases'/f'{i:04}.json'
    case=campaign.files.read(casefile)
    cfg=dict(case['cfg'])
    cfg.update(keys=cfg['stats'][12:15], room=int(cfg['stats'][8]), offers=[],
               potion_stream=cfg['streams']['potion'])
    slot=next(j for j,kind in enumerate(cfg['belt']) if kind in ('EntropicBrew','Fruit Juice'))
    if branch not in ('drink','discard','pick_drink','pick_discard','carry'):
        raise ValueError(branch)
    prefix=['card'] if branch.startswith('pick_') else []
    commands=prefix+([] if branch=='carry' else ['potion '+('use' if 'drink' in branch else 'discard')+' '+str(slot)])
    for tag,v,level,group,_,_ in cfg['physical']:
        v=int(v)
        if tag in (1,14):continue
        if tag==2: cfg['offers'].append(['RELIC', native_class(loot.REL[v])])
        elif tag==3: cfg['offers'].append(['POTION',loot.POTIONS[v]])
        elif tag==4: cfg['offers'].append(['GOLD',v])
        elif tag==5: cfg['offers'].append(['KEY',v])
        elif tag!=6:raise ValueError(tag)
    cfg['commands']=commands
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.relicOffer='+str(folder/'start')]
    with TemporaryDirectory() as temp:
        src=Path(temp)/'RelicOffer.java';src.write_text(java())
        doc=live.run(case['job']['seed'],f'reward-bottle-{i}-{branch}',[src],HERE/'peer.py',prepare)
    doc.update(input_sha=campaign.files.sha(casefile),index=i,branch=branch,commands=commands,
               scope='Original potion actions on a restored reward screen; existing offers are fixture inputs.')
    campaign.files.write(HERE/f'RETAIL_{i}_{branch}.json',doc)
    print(i,branch,[(r['hp'],r['belt']) for r in doc['rows']],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('index',type=int);parser.add_argument('branches',nargs='+')
    args=parser.parse_args()
    for branch in args.branches:run(args.index,branch)
