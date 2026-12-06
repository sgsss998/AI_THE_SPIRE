"""Measure the historical C++ solver against complete physical candidate menus."""
from pathlib import Path
from . import linked,audit,build
from .. import paired
def run(folder):
    module=linked.planner(Path(folder));issues=[]
    for case in audit.NAMES:
        e,s,f,r=audit.baseline(case)
        for index,row in enumerate(r['rows']):
            if row['command'] is None:break
            bindings=audit.physical(e,f);order=e._raw.hand_order;edges=module.menu(e._source._env)
            if order.active and e._raw.choice_metadata['selection']['multi_task']:
                required={tuple([i]) for i in order.all}
                if e._raw.choice_metadata['selection']['can_pick_zero']:required.add(())
                offered={tuple(xs) for kind,xs in edges if kind=='select-and-confirm'}
                shape='physical single-card choice with confirmation'
            else:
                required={xs[0] for xs in bindings.values()};offered={x for kind,x in edges if kind=='native'};shape='primitive action'
            if required!=offered:
                issues.append(dict(case=case,index=index,kind=shape,missing=sorted(required-offered),extra=sorted(offered-required)))
            a=paired.action(row['command']);f=paired.sim.step(s,f,a)
    paired.campaign.write(audit.HERE/'HISTORICAL_MENU.json',dict(signature=build.signature(False),issues=issues))
if __name__=='__main__':
    import sys
    run(sys.argv[1])
