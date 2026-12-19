"""Run two different original targets and observe whether the first corpse settles without a game action."""
from concurrent.futures import ThreadPoolExecutor
from . import run,slime_targets

def variant(peer, target, wait):
    code=slime_targets.transform(peer)
    marker="\n                ident=(snapshot['decision_hash'],aid)"
    assert code.count(marker)==1
    injection="""
                if index==282 and WAIT_FOR_CORPSE:
                    monsters=g['combat_state']['monsters'];dead=monsters[2]
                    if len(monsters)!=5 or dead['id']!='SpikeSlime_M' or dead['current_hp']!=0:raise ValueError('Different death')
                    trace=out/'CORPSE_WAIT.jsonl'
                    if not trace.exists():record(trace,dict(phase='first',index=index,snapshot=snapshot))
                    if dead['powers']:
                        query=min(query,time.monotonic()+.25)
                        continue
                    record(trace,dict(phase='cleared',index=index,snapshot=snapshot))
                if index==288:
                    positions=slime_positions(raw)
                    if positions!=[0,3,6] or cmd!='play 2 3':raise ValueError('Original target or hand changed')
                    aid=(positions.index(ALT_TARGET)+1)*10+1
                    if aid not in legal:raise ValueError('Alternate target is unavailable')
                    act=tools[0].from_id(aid);cmd=slime_command(act,positions);key=None
                    if cmd!='play 2 '+str(ALT_TARGET):raise ValueError('Bad physical target')
                    reason='original alternate medium slime target'
"""
    code=code.replace(marker,injection.replace('WAIT_FOR_CORPSE',repr(wait)).replace('ALT_TARGET',repr(target))+marker)
    compile(code,'slime_alternate_peer','exec')
    return code

def one(spec):
    target,wait=spec
    run.retry(f'target{target}_wait{int(wait)}_01',lambda peer:variant(peer,target,wait))

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(one,((0,False),(6,True))))
