"""Restore the last normal turn of #5691 before Well-Laid Plans interrupts the enemy turn."""
from . import source
from ..registered_unified_candidate import edition
from ..following_combat.capture import replay,step

def run():
    job,r=source.registration(source.FOLDER/'5691.json.gz')
    acts=r['actions'];assert acts[-3:]==[170,110,172]
    e,s,f=replay(edition,job,acts[:-3]);b=source.snapshot(e,f)
    frames=[]
    for action in acts[-3:]:
        f=step(s,f,action)
        sel=e._raw.choice_metadata.get('selection',{})
        frames.append(dict(action=action,selection={k:sel.get(k) for k in ('task_name','pick_count','can_pick_zero','selected_original_slots_in_order')},snapshot=source.snapshot(e,f)))
    source.campaign.files.write(source.HERE/'RETAIN.json',dict(job=job,before=b,frames=frames))

if __name__=='__main__':
    run()
