"""Exercise each newly registered operation through the public Gym as well as the field-by-field model comparison."""
from . import edition,source

def run():
    sig=edition.interface_signature().state_sha256;d=source.HERE/'replays'/sig
    names=('RETAIL_3096_drop_3_-1.json','RETAIL_3096_reject_1_-1.json','RETAIL_4166_use_2_2.json','DELAY_FUNGI_1.json','DELAY_FUNGI_3.json','DELAY_FUNGI_5.json','RETAIL_8508_use_0_0.json','RETAIL_8508_use_3_-1.json')
    result=[]
    for name in names:
        native=source.files.read(source.HERE/name);i=native['spec'][0];c=source.files.read(source.HERE/f'CASE_{i}.json')
        pair=source.files.read(d/('PAIR_'+name));clock={x['before_command'] for x in pair['elapsed']};job=c['job'];q=job['process_rng']
        env=edition.SilentA20(process_master='actual-public-discovery-offer');env.reset(seed=job['seed'],options={'process_words':q['initial_words'],'shop_pitch':q['shop_pitch']})
        def step(a):
            assert env.action_masks()[a]
            o,_,end,tr,info=env.step(a);assert not end and not tr
            assert tuple(o)==env.frame.state.vector and list(info['action_mask'])==list(env.action_masks())
        for a in c['prefix'][:-2 if native.get('began_with_lethal') else -1]:step(a)
        trace=[]
        for j,r in enumerate(native['rows']):
            cmd=r['command'];actual=pair['records'][j]
            if j in clock:step(223);trace.append(223)
            assert list(env.action_masks().nonzero()[0])==actual['rights']
            if cmd in ('stop','hold'):continue
            if cmd=='primary':a=70
            elif cmd.startswith('play '):a=c['prefix'][-2]
            elif cmd.startswith(('offer ','choose ')):a=110+int(cmd.split()[-1])
            elif cmd=='skipoffer':a=177
            elif cmd=='confirm':a=172
            elif cmd.startswith('reject '):
                assert not env.action_masks()[70+int(cmd.split()[-1])];continue
            else:a=(70 if cmd.startswith('potion use') else 105)+int(cmd.split()[-1])
            step(a);trace.append(a)
        result.append(dict(index=i,native=source.files.sha(source.HERE/name),pair=source.files.sha(d/('PAIR_'+name)),actions=trace));env.close();print(name,trace,flush=True)
    source.files.write(d/'FOCUSED_GYM.json',dict(signature=sig,probes=result))
if __name__=='__main__':run()
