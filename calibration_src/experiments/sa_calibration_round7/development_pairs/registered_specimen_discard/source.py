from pathlib import Path
from ..registered_boss_threshold import source as parent,edition as previous
from ..following_combat.capture import replay,step,legal
from ... import campaign

HERE=Path(__file__).resolve().parent
def data():
    source=parent.HERE/'UNRESOLVED_1034.json'
    old=campaign.read(source);info=campaign.read(parent.HERE/'INPUT_1034.json')
    assert old['seed']==info['job']['seed'] and old['signature']==previous.interface_signature().state_sha256
    return old,info['job']

def position():
    old,job=data();snap=old['before']
    inventory=campaign.read(HERE/'INVENTORY.json')
    assert inventory['packet']==snap['packet'] and not inventory['nightmares'] and not inventory['nightmare_counts']
    stacks=[[[snap['cards'][row[0]-1],*row[1:]] for row in pile] for pile in snap['piles'][:3]]
    return dict(seed=old['seed'],index=1034,hp=61,poison=0,held=['SnakeRing','TheSpecimen','Boot'],
        split=True,stats=snap['cash_hp'],vitals=snap['resources'][2:5],actor_rows=snap['raw_rows'],
        all_piles=[*stacks,inventory['exhaust']],master_deck=inventory['master_deck'],
        powers=snap['rows']['rows'],source=campaign.sha(parent.HERE/'UNRESOLVED_1034.json'))
