"""Run Unload against a living, unblocked louse before continuing into the registered potion grid."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import original,source
from ..joint_death_cases.source import snap
from ..fixed_hand_bottles.session import reader

def run(branch):
    i=1504;job,row,actions=source.case(i)
    assert actions[-3:]==[20,10,70]
    e,s,f=source.replay(source.parent,job,actions[:-3]);b=snap(e,f);pp=b['player']
    cfg=source.campaign.read(source.HERE/'RETAIL_1504_0.json')['cfg']
    names=lambda pile:[[b['cards'][r[0]-1],*r[1:]] for r in pile]
    cfg.update(actors=b['rows']['rows'],piles=[names(p) for p in b['piles'][:3]],exhaust=names(reader().exhaust(e._source._env)),
        energy=int(pp['energy']),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,
        powers={k[7:].upper():int(v) for k,v in pp.items() if k.startswith('status_')},
        commands=['play 1 1','play 1 0','potion use 0','choose '+str(branch),'stop'])
    assert [(a['hp'],a['block']) for a in cfg['actors']]==[(16,0),(12,0)] and cfg['piles'][0][0][0]=='Unload'
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        path=Path(tmp);peer=path/'peer.py'
        text=(source.HERE/'peer.py').read_text().replace("if len(w['enemies'])!=len(cfg['actors']) or any((m['hp'],m['gone'])!=(t['hp'],not t['targetable']) for m,t in zip(w['enemies'],cfg['actors'])):continue","if len(w['enemies'])!=2 or (not rows and [m['hp'] for m in w['enemies']]!=[16,12]):continue")
        peer.write_text(text);rf=path/'CurlRoom.java';wf=path/'FixtureHand.java';rf.write_text(original.room());wf.write_text(original.witness())
        files=[rf,wf,original.exits.source.HERE/'PriorCasualty.java']
        real=original.live.run(job['seed'],'causal-liquid-'+str(branch),files,peer,prepare);real['peer']=source.campaign.sha(peer)
    real.pop('last',None);real.update(cfg=cfg,case=source.campaign.sha(source.HERE/'CASE_1504.json'))
    source.campaign.write(source.HERE/f'CAUSAL_LIQUID_{branch}.json',real)
    print(branch,[(r['command'],[(m['current_hp'],m['block'],m['is_gone']) for m in r['actors']]) for r in real['rows']],flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]:run(int(a))
