"""Repeat the original process assignment twice and drive the public Gym independently until the real endpoint."""
import gzip,json,sys
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_selection_controls import natural as original
from ..registered_permanent_picker_belt import receipts
from ..registered_combat_and_merchant_gifts.run import verify
from ..following_combat import capture as hand
from . import source

def run(edition,c):
    i=c['index'];j=c['job'];sig=edition.interface_signature();d=source.HERE/'replays'/sig.state_sha256
    trial=bind(original.one,edition=edition,geometry=edition.geometry,source=SimpleNamespace(HERE=source.HERE,files=source.files,hand=hand),build=receipts.build)
    trial(dict(c,source_route=c['source']))
    n=source.files.read(d/f'NATURAL_{i}.json');r=json.loads(gzip.decompress((d/f'ROUTE_{i}.json.gz').read_bytes()))
    assert n['first_gaps']==[] and not n['counts']
    gym=edition.SilentA20(process_master='controlled-permanent-grid');proc=j['process_rng'];end=stop=None
    def reset():
        gym.reset(seed=j['seed'],options={'process_words':proc['initial_words'],'shop_pitch':proc['shop_pitch']})
    def advance(a):
        assert gym.action_masks()[a];o,_,terminal,tr,info=gym.step(a)
        assert not tr and tuple(o)==gym.frame.state.vector and tuple(info['action_mask'])==tuple(gym.action_masks())
        return terminal,info
    def first():assert not gym.frame.action_gaps and list(gym.action_masks().nonzero()[0])==n['first']
    if not n['same_old_prefix']:
        reset()
        for a in c['prefix']:advance(a)
        first()
    reset()
    for k,a in enumerate(r['actions'],1):
        try:terminal,info=advance(a)
        except ValueError as err:
            pt=r['first_partial'] or r['stop'];assert pt and pt['step']==k
            stop=dict(step=k,page=pt['after']['page'],gaps=pt['after']['gaps'],message=str(err));break
        if n['same_old_prefix'] and k==c['step']:first()
        if terminal:end=info['ending'];assert end==r['reason'] and k==len(r['actions']);break
    assert end or stop;gym.close()
    with edition.geometry.for_runtime(edition),edition.geometry.using(sig):extra=verify(r,edition.geometry.current(),edition,j)
    source.files.write(d/f'GYM_{i}.json',dict(signature=sig.state_sha256,index=i,source=c['source'],route=n['route'],retained_prefix=c['step'],separate_original=not n['same_old_prefix'],steps=k,ending=end,later_stop=stop,extra_receipts=extra))
    print(i,end or stop,flush=True)
if __name__=='__main__':
    from importlib import import_module
    edition=import_module('.'+sys.argv[1]+'_edition',__package__)
    for i in map(int,sys.argv[2:]):
        c=source.files.read(source.HERE/f'CASE_{i}.json');run(edition,c)
