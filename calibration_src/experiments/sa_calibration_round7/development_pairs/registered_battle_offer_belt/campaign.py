"""Follow every frozen run twice, then play the actual Gym through its newly complete first menu."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import receipts
from ..registered_selection_controls import natural
from ..registered_target_receipts import leader
from . import edition,source
import gzip,json
trial=bind(natural.one,edition=edition,geometry=edition.geometry,source=SimpleNamespace(HERE=source.HERE,files=source.files,hand=source.old.hand),build=receipts.build)
special=bind(leader.verify_row,receipts=receipts)
def run(c):
    sig=edition.interface_signature();i=c['index'];trial(dict(c,source_route=c['source']));d=source.HERE/'replays'/sig.state_sha256;j=c['job'];q=j['process_rng']
    n=source.files.read(d/f'NATURAL_{i}.json');r=json.loads(gzip.decompress((d/f'ROUTE_{i}.json.gz').read_bytes()))
    assert n['first_gaps']==[] and not n['counts']
    env=edition.SilentA20(process_master='battle-potion-offer');end=stop=None
    def reset():env.reset(seed=j['seed'],options={'process_words':q['initial_words'],'shop_pitch':q['shop_pitch']})
    def step(a):
        assert env.action_masks()[a];o,_,ended,tr,info=env.step(a);assert not tr and tuple(o)==env.frame.state.vector and tuple(info['action_mask'])==tuple(env.action_masks());return ended,info
    def first():
        assert env.frame.page=='DELEGATED' and not env.frame.action_gaps and list(env.action_masks().nonzero()[0])==n['first']
    if not n['same_old_prefix']:
        reset()
        for a in c['prefix']:step(a)
        first()
    reset()
    for k,a in enumerate(r['actions'],1):
        try:ended,info=step(a)
        except ValueError as ex:
            z=r['first_partial'] or r['stop'];assert z and z['step']==k;stop=dict(step=k,page=z['after']['page'],gaps=z['after']['gaps'],message=str(ex));break
        if n['same_old_prefix'] and k==c['step']:first()
        if ended:end=info['ending'];assert end==r['reason'] and k==len(r['actions']);break
    assert end or stop;env.close()
    with edition.geometry.for_runtime(edition),edition.geometry.using(sig):extra=special(r,edition.geometry.current(),edition,j)
    source.files.write(d/f'GYM_{i}.json',dict(signature=sig.state_sha256,index=i,source=c['source'],route=n['route'],preverified=c['step'],separate_original=not n['same_old_prefix'],steps=k,ending=end,later_stop=stop,target_receipts=extra))
    print(i,end or stop,flush=True)
if __name__=='__main__':
    for c in source.cases():run(c)
