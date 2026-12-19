"""Revisit the 12 historical reward menus, reloading this edition for every permitted action."""
from ... import context,verify as origin
from . import batch,verify,edition

def run():
    jobs={r['seed']:r for r in verify.registered()};result=[]
    for sample in context.routes():
        route=dict(sample,process=jobs[sample['seed']])
        if route['seed']==1000045:
            pos=123
            _,s,ack=context.at(route,edition,pos)
            legacy= context.at(route,context.base,pos)[2]
            assert ack.page=='REST_PROCEED' and legacy.state.vector[6]==5 and 171 in context.legal(ack)
            mapped=context.step(s,ack,171)
            assert ack.state.vector[:6]==mapped.state.vector[:6]==legacy.state.vector[:6] and mapped.state.vector[17:22]==legacy.state.vector[17:22]
            assert mapped.state.vector[6]==5 and context.legal(mapped)==context.legal(legacy)
            route=dict(route,actions=route['actions'][:pos]+[171]+route['actions'][pos:])
        _,_,f=context.at(route,edition)
        cases=[origin.branch(route,a,edition) for a in context.legal(f)]
        result.append(dict(seed=route['seed'],index=route['index'],public_menu=context.legal(f),cases=cases))
        print(route['seed'],route['index'],len(cases),flush=True)
    assert len(result)==12 and sum(len(r['cases']) for r in result)==65
    verify.write(batch.HERE/'REWARD_BRANCHES.json',result)
if __name__=='__main__':run()
