"""Recheck every action of the registered three-key Heart route after merging the physical rules."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..natural_act_four import act_four
from . import edition,campaign

def run():
    original=act_four.arena.HERE/'ACT4_FURTHEST.json'
    goal=campaign.files.read(original)
    assert campaign.files.sha(original)=='c64de5378e5b693a9cdf5d64dccb0dc00b52d79431634459b1b4ea958fb46d58'
    with TemporaryDirectory() as folder:
        temp=Path(folder)
        (temp/'source.json').write_bytes(original.read_bytes())
        arena=SimpleNamespace(HERE=temp,write=act_four.arena.write)
        verify=bind(act_four.verify,cultist_blast=edition,arena=arena)
        done=verify('source.json','first.json')
        repeat=verify('source.json','second.json')
    assert done==repeat and done['actions']==goal['actions']
    assert done['ending']['won'] and done['ending']['resources']==goal['ending']['resources']
    assert done['milestones']==goal['milestones']
    campaign.files.write(campaign.HERE/'HEART_REPLAY.json',dict(source=campaign.files.sha(original),
        decisions=len(done['actions']),version=edition.interface_signature().state_sha256,
        ending=done['ending'],milestones=done['milestones'],repeat_frame_sha256=done['action_frames_sha256']))
    print(done['ending']['resources'],done['action_frames_sha256'],flush=True)
if __name__=='__main__':run()
