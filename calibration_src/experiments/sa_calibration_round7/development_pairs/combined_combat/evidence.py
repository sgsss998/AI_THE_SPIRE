"""Rerun original-bound wide regressions without updating the previously signed source archives."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import pair
from ..gremlin_live_targets.wide import smoke,seven
from ..escape_serpent_fruit import verify as fruit
from . import campaign,edition,native_compare

def sink(destination):
    files=campaign.files
    return SimpleNamespace(read=files.read,sha=files.sha,write=lambda p,r:files.write(destination/p.name,r))

def roster(folder):
    out=sink(folder)
    bridge=SimpleNamespace(**dict(vars(native_compare),measured_fight=seven.compare.measured_fight,parent=seven.compare.parent))
    bind(seven.run,campaign=out,edition=edition,compare=bridge)()
    bind(smoke.run,campaign=out,edition=edition,compare=bridge,geometry=campaign.geometry)()
    measured=out.read(folder/'NINE_PAIR.json');assert measured['dims']==[3652,224] and len(measured['reverse_map'])==11
    assert measured['source_damage']==out.sha(smoke.HERE/'ORIGINAL_RIGHTS.json')
    return measured

def bottles(folder):
    retained,job=fruit.original()
    rows=[fruit.branch(edition,retained['actions'],job,scene,op) for scene,op in
          [('continue','use'),('continue','discard'),('leave','use'),('leave','discard'),('decline','discard'),('smoke','use'),('smoke','discard')]]
    campaign.files.write(folder/'FRUIT.json',dict(signature=edition.interface_signature().metadata(),branches=rows,frames=sum(len(b['frames']) for b in rows)))

def all_cases(folder):
    roster(folder);bottles(folder);pair.compare(edition,folder/'CARD_PAIR.json')

if __name__=='__main__':
    import sys
    folder=campaign.HERE
    tests={'roster':roster,'fruit':bottles,'cards':lambda p:pair.compare(edition,p/'CARD_PAIR.json')}
    for n in sys.argv[1:]:tests[n](folder)
