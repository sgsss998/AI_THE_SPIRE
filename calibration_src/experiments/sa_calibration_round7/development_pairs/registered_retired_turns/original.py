"""Replay the killing input, subsequent card choices, and the later end turn on the original engine."""
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_casualty_continuity.original import command
from ..registered_ordinary_lethal import original as physical
from ..registered_death_lifecycle import original as early
from ..registered_remaining_deaths import capture
from ..registered_looter_terminal.audit import read_packed
HERE=Path(__file__).resolve().parent
IDS=(8853,6362,6743,5886,5809)

def origin(i):
    sig=capture.edition.interface_signature().state_sha256
    route=capture.HERE/'states'/sig/f'{i:04}.json.gz';new=read_packed(route)
    start=(physical.capture.HERE if i==5809 else early.HERE)/f'CASE_{i}.json'
    case=capture.d.read(start);actions=new['inputs'][case['old']-1:]
    assert actions[0]==case['action'] and actions[-1]==170 and not new['summary']['new']
    return start,route,case,actions

def run(i):
    initial,route,case,actions=origin(i);db=capture.d;saved={}
    def retail(seed,label,classes,peer,prep):
        def setup(folder,display):
            o=prep(folder,display);p=folder/'plan';cfg=json.loads(p.read_text())
            cfg['commands']=[*map(command,actions),'stop']
            cfg['screens']=['HAND_SELECT' if c.startswith(('choose','confirm')) else 'NONE' for c in cfg['commands']]
            p.write_text(json.dumps(cfg));saved.update(cfg);return o
        return early.previous.live.run(seed,'retired-next-turn-'+str(i),classes,peer,setup)
    def output(_,doc):
        doc.update(setup=saved,original_initial=db.sha(initial),later_route=db.sha(route),actions=actions)
        db.write(HERE/f'ORIGINAL_{i}.json',doc)
    if i==5809:
        old=SimpleNamespace(**dict(vars(physical.old),previous=SimpleNamespace(**dict(vars(physical.old.previous),live=SimpleNamespace(run=retail)))))
        d=SimpleNamespace(read=db.read,write=output,sha=db.sha)
        return bind(physical.run,old=old,survey=SimpleNamespace(**dict(vars(physical.survey),d=d)))(str(i))
    previous=SimpleNamespace(**dict(vars(early.previous),live=SimpleNamespace(run=retail)))
    d=SimpleNamespace(read=early.campaign.read,write=output,sha=early.campaign.sha)
    return bind(early.run,previous=previous,campaign=d)((i,'present'))

if __name__=='__main__':
    errors=[]
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):
        try:run(i)
        except RuntimeError as exc:
            path=Path(str(exc));errors.append((i,str(exc)))
            if path.is_file():(HERE/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(path.read_bytes())
            print('original stopped',i,str(exc),flush=True)
    if errors:raise RuntimeError(errors)
