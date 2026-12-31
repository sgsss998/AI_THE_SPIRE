"""Restore two physically recorded campfire inputs omitted from the older tea comparison."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...late_shops.courier.training import geometry
from ...oracles import current
from .session import TAG


def run(edition, output):
    old=current.old
    tea_case=old.read(old.checked_file(old.R2,'boss/PREFIX.json'))['cases'][0]
    location=Path(tea_case['source'])
    raw, attempts=old.read_case(location,tea_case['seed'])
    additions=[]
    for seq in (698,749):
        before, after = (raw[i]['raw']['game_state'] for i in (seq,seq+1))
        receipt=old.receipt(location,raw,attempts[seq],seq)
        assert receipt['action']==171 and receipt['command']=='proceed' and before['screen_type']=='REST' and after['screen_type']=='MAP'
        assert all(before[k]==after[k] for k in ('seed','floor','current_hp','gold','deck','potions'))
        additions.append(receipt)

    def tea_pair(version, make_session, actions, *args):
        if TAG in version.interface_signature().state_version:
            if set(r['sequence'] for r in actions) & {698,749}:
                raise ValueError('The retained tea witness already contains a campfire acknowledgement')
            actions=sorted([*actions,*additions],key=lambda r:r['sequence'])
        return old.tea_pair(version,make_session,actions,*args)

    ref=SimpleNamespace(**dict(vars(old),tea=bind(old.tea,tea_pair=tea_pair)))
    bind(current.run,geometry=geometry,old=ref)(edition,output)
    data=old.read(output)
    data['restored_original_inputs']=[dict(sequence=r['sequence'],action=r['action'],before=r['before_hash'],after=r['after_hash']) for r in additions]
    old.write(output,data)


if __name__=='__main__':
    cli=ArgumentParser()
    cli.add_argument('edition');cli.add_argument('output',type=Path)
    args=cli.parse_args();run(args.edition,args.output)
