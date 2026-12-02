"""Restore the second #1471 hand decision and compare consuming, discarding and retaining Swift Potion."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import other,source
from ..advanced import edition as origin

HERE=Path(__file__).resolve().parent
def room():
    return other.room().replace('case "THIEVERY":','case "AFTER_IMAGE":return new AfterImagePower(owner,amount);case "THIEVERY":')

inputs=bind(other.inputs,parent=origin)
def prepare(c,slot,mode):
    cfg=inputs(c,slot,'use' if mode in ('retain','immediate') else mode)
    if mode=='retain':cfg['commands'].remove('potion use 0')
    if mode=='immediate':
        actions=cfg['commands'];actions[1],actions[2]=actions[2],actions[1]
    return cfg

run=bind(other.run,HERE=HERE,room=room,inputs=prepare)
if __name__=='__main__':
    import sys
    original=source.HERE/'LATER_1471.json'
    doc=source.campaign.read(original)
    assert doc['menu']['belt']==['Swift Potion',None] and doc['step']==287
    file=HERE/'CASE_1471.json'
    if not file.exists():file.write_bytes(original.read_bytes())
    assert source.campaign.sha(file)==source.campaign.sha(original)
    for mode in sys.argv[1:]:run(1471,0,mode)
