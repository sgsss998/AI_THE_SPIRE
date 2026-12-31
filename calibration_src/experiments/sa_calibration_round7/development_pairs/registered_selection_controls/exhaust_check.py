"""Observe original reset, the same exhausted physical ID, public Gym wait and its negative controls."""
from . import complete,source,exhaust,timing
from .gym_complete import SilentA20
from ..fixed_hand_bottles.session import reader

def check():
    cfg=source.files.read(source.HERE/'CASE_6248.json');r=source.files.read(source.HERE/'TRACE_6248_0_1.json')
    base=cfg['job'];rng=base['process_rng']
    with complete.geometry.for_runtime(complete):shape=complete.geometry.describe(complete.interface_signature())
    last=[q for q in r['trace'] if q['event']=='reset' and q['id']=='Night Terror'][-1];uid=last['uuid']
    assert last['before']==0 and last['after']==3 and any('ExhaustCardEffect.update' in p for p in last['stack'])
    assert [(x[0],x[3]) for x in r['rows'][-2]['witness']['exhaust'] if x[1]=='Night Terror']==[(uid,0)]
    assert [(x[0],x[3]) for x in r['rows'][-1]['witness']['exhaust'] if x[1]=='Night Terror']==[(uid,3)]
    outputs=[];ends=[]
    for wait in (False,True):
        env=SilentA20(process_master='exhaust-cost-clock');env.reset(seed=base['seed'],options={'process_words':rng['initial_words'],'shop_pitch':rng['shop_pitch']})
        def step(a):
            assert env.action_masks()[a],(a,env.frame.page)
            o,_,_,_,info=env.step(a);assert tuple(o)==env.frame.state.vector and tuple(info['action_mask'])==tuple(env.action_masks())
        for a in cfg['prefix']+[70,110,172]:step(a)
        f=env.frame;ident=exhaust.read(f.state.vector);assert ident is not None and env.action_masks()[223]
        def cost():return [(card[1],card[4]) for card in reader().exhaust(env.engine._source._env) if card[1]==ident]
        assert cost()==[(ident,0)]
        if wait:
            step(223);n=env.frame;assert exhaust.read(n.state.vector) is None and cost()==[(ident,3)] and not env.action_masks()[223]
            with complete.geometry.for_runtime(complete),complete.geometry.using(complete.interface_signature()):receipt=timing.note(f,223,n,0,complete.geometry)
            row=dict(model_interface=dict(version=shape.version,actions=shape.actions,observation=shape.width),actions=[223],extended_actions=[receipt]);
            def unknown(row,shape):raise ValueError('Unknown contextual wait')
            timing.verify_extra(row,shape,unknown)
            for bad in [[],[receipt,receipt],[dict(receipt,instance=-1)],[dict(receipt,after_cost=0)],[dict(receipt,card=-1)]]:
                try:timing.verify_extra(dict(row,extended_actions=bad),shape,unknown)
                except (ValueError,AssertionError):pass
                else:raise AssertionError('Malformed receipt accepted')
            try:env.step(223)
            except ValueError:pass
            else:raise AssertionError('Second wait was available')
        step(170);ends.append((env.frame.state.vector,tuple(env.action_masks())))
        outputs.append(dict(wait=wait,instance=ident,original_uuid=uid,after_end_cost=cost(),after_end=source.hand.legal(env.frame)))
        env.close()
    assert ends[0]==ends[1]
    out=dict(original=source.files.sha(source.HERE/'TRACE_6248_0_1.json'),original_stacks=last['stack'],public=outputs,receipt=receipt,equal_next_turn=True,signature=complete.interface_signature().state_sha256)
    folder=source.HERE/'replays'/out['signature'];source.files.write(folder/'EXHAUST_CHECK.json',out)
    print('OK',out['signature'],outputs,flush=True)
if __name__=='__main__':check()
