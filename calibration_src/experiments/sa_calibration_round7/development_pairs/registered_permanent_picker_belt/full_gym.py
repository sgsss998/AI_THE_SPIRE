"""Verify the historical first decision and the newly chosen deterministic route separately if they diverge."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import complete,source

def one(i):
    sig=complete.interface_signature().state_sha256;folder=source.HERE/'replays'/sig
    c=source.files.read(source.HERE/f'CASE_{i}.json');n=source.files.read(folder/f'NATURAL_{i}.json');r=json.loads(gzip.decompress((folder/f'ROUTE_{i}.json.gz').read_bytes()))
    j=c['job'];q=j['process_rng'];env=complete.SilentA20(process_master='verified-inventory-grid')
    def reset():return env.reset(seed=j['seed'],options={'process_words':q['initial_words'],'shop_pitch':q['shop_pitch']})
    def step(a):
        assert env.action_masks()[a];o,_,term,trunc,info=env.step(a);assert not trunc and tuple(o)==env.frame.state.vector and tuple(info['action_mask'])==tuple(env.action_masks());return term,info
    def expect_first():assert not env.frame.action_gaps and list(env.action_masks().nonzero()[0])==n['first'] and env.frame.page==c['actual_page']
    if not n['same_old_prefix']:
        reset()
        for a in c['prefix']:step(a)
        expect_first()
    reset();end=None;failure=None;count=0
    for count,aid in enumerate(r['actions'],1):
        try:done,info=step(aid)
        except ValueError as ex:
            failure=dict(step=count,action=aid,error=str(ex),raw_page=env.engine._current.page);break
        if n['same_old_prefix'] and count==c['step']:expect_first()
        if done:
            assert count==len(r['actions']) and info['ending']==r['reason'];end=info['ending'];break
    if failure:
        positions=[z['step'] for z in (r['first_partial'],r['first_semantic'],r['stop']) if z and 'step' in z];assert positions and min(positions)==count
    else:assert end or r['stop']
    verified=count-int(failure is not None)
    if n['same_old_prefix']:assert verified>=c['step']
    source.files.write(folder/f'GYM_{i}.json',dict(index=i,signature=sig,route=n['route'],actions=len(r['actions']),verified_through=verified,ending=end,external_boundary=failure,
                      first_step=c['step'],exact_original_prefix_verified=True,separate_original_replay=not n['same_old_prefix']))
    env.close();print(i,end or failure,flush=True)
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[1:]] or [c['index'] for c in source.cases()]
    with ProcessPoolExecutor(max_workers=1) as pool:list(pool.map(one,ids))
