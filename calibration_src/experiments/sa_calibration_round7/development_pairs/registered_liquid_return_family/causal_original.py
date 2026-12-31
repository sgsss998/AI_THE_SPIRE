"""Let the original game apply the lethal card before exercising the potion; preserve the first stable UI."""
import argparse,json
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import source,original

def run(task):
    i,j=task;h=source.HERE;negative=j==-1;initial=source.files.read(h/f'CAUSAL_{i}.json');case=source.files.read(h/f'CASE_{i}.json')
    sequence=initial['states'];commands=[];screens=[];saved={}
    for x in sequence:
        a=x['a'];page=x['page']
        if 0<=a<60:cmd=original.cards.command(a);screen='NONE'
        elif a==170:cmd='end';screen='NONE'
        elif a==172:cmd='confirm';screen='HAND_SELECT'
        elif 70<=a<75:cmd='potion '+('discard' if negative else 'use')+' '+str(a-70);screen='NONE'
        elif 110<=a<170:
            if negative and page=='LIQUID_MEMORIES_DISCARD':continue
            cmd='choose '+str(j if j is not None and page=='LIQUID_MEMORIES_DISCARD' else a-110)
            screen='GRID' if page=='LIQUID_MEMORIES_DISCARD' else 'HAND_SELECT'
        else:raise ValueError((a,page))
        commands.append(cmd);screens.append(screen)
    cmds=commands+['stop'];screens+=['NONE']
    def read(_):return dict(case,state=[initial['before']])
    def write(_,doc):
        chosen=case['actions'][1]-110 if j is None else j
        doc.update(inputs=saved,peer=source.files.sha(h/'causal_peer.py'),causal=source.files.sha(h/f'CAUSAL_{i}.json'))
        source.files.write(h/f'ORIGINAL_CAUSAL_{i}_{chosen}.json',doc)
    def call(seed,label,classes,peer,prepare):
        def setup(root,display):
            options=prepare(root,display);cfg=json.loads((root/'plan').read_bytes());cfg.update(commands=cmds,screens=screens)
            (root/'plan').write_text(json.dumps(cfg));saved.update(cfg);return options
        return original.live.run(seed,'causal-'+label,classes,h/'causal_peer.py',setup)
    fake=SimpleNamespace(HERE=h,files=SimpleNamespace(read=read,write=write,sha=source.files.sha))
    def native_room():
        return original.room().replace('case "THIEVERY":','case "VIGOR":return new com.megacrit.cardcrawl.powers.watcher.VigorPower(owner,amount);case "THIEVERY":')
    return bind(original.run,room=native_room,source=fake,live=SimpleNamespace(run=call))(task)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cases',nargs='+');p.add_argument('--workers',type=int,default=2);args=p.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for r in pool.map(run,[(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None) for x in args.cases]):print(r,flush=True)
