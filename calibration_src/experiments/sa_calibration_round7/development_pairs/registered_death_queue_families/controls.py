"""Challenge the causal selector with a live sibling, pending actions, changed ownership and revived actors."""
from copy import deepcopy
from . import barrier,survey

def run():
    out=[]
    for i in (3736,6226,7723,8846,9103,9937):
        c=survey.d.read(survey.old.HERE/f'CASE_{i}.json');before,after=[c[k]['rows'] for k in ('before','after')]
        step=after['steps'];targets=barrier.gone(before,after,step)
        assert targets and all(after['rows'][r[0]]['hp']==0 for r in targets)
        changed={}
        for key,val in [('queue',2),('card_queue',1),('undecided',False),('over',True),('input',2),('alive',before['alive'])]:
            assert not barrier.gone(before,dict(after,**{key:val}),step);changed[key]=True
        for key in ('half_dead','escaping','will_escape'):
            b=deepcopy(after);b['rows'][targets[0][0]][key]=True;assert not barrier.gone(before,b,step);changed[key]=True
        assert not barrier.gone(before,after,step+1)
        b=deepcopy(after);b['rows'][0]['max']+=1;assert not barrier.gone(before,b,step)
        native=survey.d.read(survey.HERE/f'ORIGINAL_{i}_present.json')
        assert all(native['rows'][-1]['actors'][r[0]]['block']==0 for r in targets)
        out.append(dict(index=i,physical_slots=[r[0] for r in targets],bad_inputs=[*changed,'wrong_revision','roster_replaced']))
    survey.d.write(survey.HERE/'CONTROLS.json',out)
if __name__=='__main__':run()
