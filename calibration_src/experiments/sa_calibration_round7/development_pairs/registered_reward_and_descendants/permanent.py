"""Recheck original encounters on the assembled edition without rewriting any parent receipts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ..registered_bowl_following import paired as following
from ..registered_looter_bowl import paired as purse
from ..registered_specimen_discard import paired as discard, original
from ..registered_specimen_discard.descendants import paired as splits
from ..registered_stage_calibration import heart_vectors
from . import edition, recheck

def run():
    sig = edition.interface_signature().state_sha256
    signed = SimpleNamespace(HERE=recheck.HERE, files=campaign)
    bind(heart_vectors.run, edition=edition, campaign=signed)()
    proof = []
    purses = bind(purse.run, edition=edition)
    for index in (1096,2499,3588):
        for branch in ('card','bowl','pass') + (() if index == 1096 else ('take1','take2')):
            rows = purses(index,branch)
            proof.append(dict(type='stolen purse',index=index,branch=branch,frames=len(rows)+1))
    with TemporaryDirectory() as t:
        folder = Path(t)
        for f in following.capture.HERE.iterdir():
            if f.name.startswith(('ORIGINAL_', 'CASE_', 'GENERATE_')):
                (folder/f.name).write_bytes(f.read_bytes())
        isolated = SimpleNamespace(HERE=folder,campaign=campaign)
        replay = bind(following.run, capture=isolated, edition=edition)
        for index in (1096,2499):
            for branch in ('card','bowl','pass') + (() if index == 1096 else ('take1','take2')):
                replay(index,branch)
                pair=campaign.read(folder/f'PAIRED_{index}_{branch}.json')
                assert pair['signature']==sig
                proof.append(dict(type='following reward',index=index,branch=branch,frames=len(pair['rows'])))
    check = bind(discard.check,edition=edition)
    for branch in original.PLANS:
        proof.append(dict(type='physical discard',index=1034,branch=branch,frames=check(branch)['frames']))
    check = bind(splits.check,edition=edition,compare=bind(splits.compare,edition=edition))
    for name, actions in [('TERMINAL.json',[170,33,32,170])]+[(f'RETAIL_{k}.json',[170,(k+1)*10+2]) for k in (0,2,4)]:
        proof.append(dict(type='physical slime split',index=1034,branch=name,frames=check(name,actions)['frames']))
    campaign.write(recheck.HERE/'PERMANENT.json',dict(signature=sig,original_samples=proof,
        frames=sum(i['frames'] for i in proof),victory_route=campaign.sha(recheck.HERE/'HEART_VECTORS.json')))
    print(len(proof),sum(i['frames'] for i in proof),flush=True)

if __name__=='__main__':
    run()
