"""Start the installed original game at the archived two-live-louse position, before either foe takes damage."""
from pathlib import Path
import json
from . import original,source
from ..following_combat.capture import replay,step
from ..registered_liquid_return_family.source import snapshot
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from concurrent.futures import ThreadPoolExecutor
def prepare_case():
    job,actions=source.case()
    e,s,f=replay(source.baseline,job,actions[:62]);env=e._source._env
    b=snapshot(e,f)
    assert [m['hp'] for m in b['rows']['rows']]==[11,14] and actions[62:66]==[12,14,170,3]
    original.base.survey.d.write(original.HERE/'CASE_9266.json',dict(index=9266,job=job,action=12,before=b))
def run(name):
    base=original.base;op=base.old.cards.command
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            args=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_bytes())
            seq=[op(12),op(14),'end',op(3),*original.BRANCHES[name],'confirm','stop']
            cfg.update(commands=seq,screens=['NONE']*4+['HAND_SELECT']*(len(seq)-5)+['NONE'])
            p.write_text(json.dumps(cfg));captured.update(cfg)
            return args
        return base.old.previous.live.run(seed,label+'-from-both-live-'+name,classes,peer,setup)
    def write(_,doc):
        doc.update(setup=captured,branch=name)
        path=original.HERE/f'FROM_BOTH_LIVE_{name}.json.gz'
        path.write_bytes(original.gzip.compress(json.dumps(doc).encode(),mtime=0))
    cc=original.copy;captured={}
    prior=cc(base.old,previous=cc(base.old.previous,live=cc(base.old.previous.live,run=native)))
    recorded=cc(base.survey,d=cc(base.survey.d,write=write))
    bind(base.run,HI=original.HERE,old=prior,survey=recorded)(9266)
if __name__=='__main__':
    prepare_case()
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,original.BRANCHES))
