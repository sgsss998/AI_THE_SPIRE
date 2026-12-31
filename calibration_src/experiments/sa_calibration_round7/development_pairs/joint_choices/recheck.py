"""Reproduce the independent original event and Smith receipts through one integrated public interface."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,campfire_event_and_nightmare as edition
from ..event_deck_selection import paired
from ..campfire_inventory import compare
HERE=Path(__file__).resolve().parent

def run():
    signature=edition.interface_signature().state_sha256
    groups={}
    for group,reference,execute,ids in (
        ('events',paired,paired.run,paired.IDS),
        ('campfires',compare,compare.check_one,sorted(r['index'] for f in (compare.CASES/'cases').glob('*.json')
            for r in [campaign.read(f)] if '/REST/REST_ROOM/' in r['previous_scene']))):
        directory=HERE/group
        directory.mkdir(exist_ok=True)
        def write(path,value):
            assert path.parent.name in ('paired','pairs')
            campaign.write(directory/path.name,value)
        storage=SimpleNamespace(read=campaign.read,sha=campaign.sha,write=write)
        check=bind(execute,edition=edition,campaign=storage)
        records=[]
        for index in ids:
            path=directory/f'{index}.json'
            if not path.exists():check(index)
            row=campaign.read(path)
            assert row['signature']==signature and row['index']==index
            records.append(dict(index=index,receipt=campaign.sha(path),frames=len(row.get('controls',row.get('phases')))))
        groups[group]=records
        campaign.write(HERE/'ORIGINAL_PAIRS.json',dict(signature=signature,groups=groups))
        print(group,len(records),sum(r['frames'] for r in records),flush=True)
if __name__=='__main__':run()
