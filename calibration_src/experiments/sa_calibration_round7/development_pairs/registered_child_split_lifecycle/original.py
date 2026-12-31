"""Exercise both generations in the original game from the same retained pre-Boss decision."""
import json,sys
from tempfile import TemporaryDirectory
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_slime_split_family import original as old
from . import source

def run(spec):
    num,*extra=str(spec).split("_");i=int(num.split('-')[0]);extra=[int(v) for v in extra]
    h=source.HERE;p=h/f'CASE_{i}.json';case=source.survey.campaign.read(p);commands=[]
    for a in [*case['actions'],*extra]:
        if a<60:cmd=old.cards.command(a)
        elif a==170:cmd='end'
        elif a==172:cmd='confirm'
        elif 110<=a<170:cmd='choose '+str(a-110)
        else:raise ValueError((i,a))
        commands.append(cmd)
    submit={}
    def call(seed,label,classes,_,prepare):
        def setup(root,display):
            result=prepare(root,display);cfg=json.loads((root/'plan').read_text());cfg['commands']=commands
            if i==5691:cfg['retain_count']=1
            (root/'plan').write_text(json.dumps(cfg));submit.update(cfg);return result
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'ShapesRoom.java';cfg=classes[0].read_text()
            cfg=cfg.replace('case "THIEVERY":','case "DRAW_CARD_NEXT_TURN":return new DrawCardNextTurnPower(owner,amount);case "ARTIFACT":return new ArtifactPower(owner,amount);case "ACCURACY":return new AccuracyPower(owner,amount);case "THIEVERY":')
            if num.endswith(('-slam','-retail')):cfg=cfg.replace('boss.damage.get(0).base','boss.damage.get(1).base')
            if num.endswith('-retail'):
                last=case['before']['hidden']['rows'][0]['last_name']
                value={'SLIME_BOSS_GOOP_SPRAY':4,'SLIME_BOSS_SLAM':1,'SLIME_BOSS_PREPARING':2,'SLIME_BOSS_SPLIT':3}[last]
                cfg=cfg.replace('boss.setMove((byte)2,AbstractMonster.Intent.ATTACK','boss.setMove((byte)1,AbstractMonster.Intent.ATTACK')
                cfg=cfg.replace('restoreMove(boss,plan.get',f'boss.moveHistory.clear();boss.moveHistory.add((byte){value});restoreMove(boss,plan.get')
            f.write_text(cfg)
            result=old.live.run(seed,'child-life-'+label,[f,*classes[1:],old.HERE/'RestoreRelics.java'],h/'peer.py',setup)
            for row in result['rows']:
                for actor in row['actors']:actor['hp']=actor['current_hp']
            return result
    def read(path):return dict(case,action=170)
    def save(path,doc):
        doc.update(case=source.survey.campaign.sha(p),inputs=submit,extra=extra,peer=source.survey.campaign.sha(h/'peer.py'))
        source.survey.campaign.write(h/f'ORIGINAL_{spec}.json',doc)
    wrapper=SimpleNamespace(read=read,write=save,sha=lambda _:source.survey.campaign.sha(p))
    print(i,bind(old.run,live=SimpleNamespace(run=call),campaign=SimpleNamespace(files=wrapper))((i,False)),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,sys.argv[1:]))
