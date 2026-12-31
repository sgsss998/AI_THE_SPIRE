"""Repeat each frozen historical game and verify its first menu and entire public Gym transcript."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_permanent_picker_belt import receipts
from ..registered_selection_controls import natural
from ..registered_target_receipts import leader
from . import edition,source
import json,gzip,sys
trial=bind(natural.one,edition=edition,geometry=edition.geometry,source=SimpleNamespace(HERE=source.HERE,files=source.files,hand=source.c),build=receipts.build)
check=bind(leader.verify_row,receipts=receipts)
def run(c):
    idx=c['index'];trial(dict(c,source_route=c['source']));sig=edition.interface_signature();d=source.HERE/'replays'/sig.state_sha256
    route=json.loads(gzip.decompress((d/f'ROUTE_{idx}.json.gz').read_bytes()));n=source.files.read(d/f'NATURAL_{idx}.json');j=c['job'];proc=j['process_rng']
    assert not n['first_gaps'] and n['same_old_prefix']
    env=edition.SilentA20(process_master='event-public-replay');env.reset(seed=j['seed'],options=dict(process_words=proc['initial_words'],shop_pitch=proc['shop_pitch']))
    stop=None;end=None
    for k,a in enumerate(route['actions'],1):
        assert env.action_masks()[a]
        try:o,_,end0,tr,info=env.step(a)
        except ValueError as ex:
            partial=route['first_partial'] or route['stop'];assert partial and partial['step']==k
            stop=dict(step=k,page=partial['after']['page'],gaps=partial['after']['gaps'],message=str(ex));break
        assert not tr and tuple(o)==env.frame.state.vector and tuple(info['action_mask'])==tuple(env.action_masks())
        if k==c['step']:assert env.frame.page=='EVENT_RESULT' and not env.frame.action_gaps and list(env.action_masks().nonzero()[0])==n['first']
        if end0:end=info['ending'];assert end==route['reason'] and k==len(route['actions']);break
    assert end or stop
    env.close()
    with edition.geometry.for_runtime(edition),edition.geometry.using(sig):extra=check(route,edition.geometry.current(),edition,j)
    source.files.write(d/f'GYM_{idx}.json',dict(signature=sig.state_sha256,index=idx,route=n['route'],preverified=c['step'],steps=k,original_prefix=n['same_old_prefix'],ending=end,later_stop=stop,target_receipts=extra))
    print(idx,end or stop,flush=True)
if __name__=='__main__':
    ids=set(map(int,sys.argv[1:]))
    for c in source.cases():
        if not ids or c['index'] in ids:run(c)
