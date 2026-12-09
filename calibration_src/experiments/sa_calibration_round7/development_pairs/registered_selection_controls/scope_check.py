"""Test the existing refusal outside the observed picker and trace identity across genuine and distorted inputs."""
from dataclasses import replace
from . import source,complete,session

def run():
    cases=source.listed();first=set(cases);old={int(x.stem.split('_')[1]) for x in source.hand.HERE.glob('CASE_*.json')}
    liquid={c['index'] for c in source.files.read(source.HERE.parent/'registered_liquid_flight/NATURAL.json')['cases']}
    assert len(old)==34 and first.isdisjoint(old) and first.isdisjoint(liquid)
    c=cases[1280];e,s,p=source.hand.replay(complete,c['job'],c['prefix'][:-1]);assert session.context(e,e._current) is None
    f=source.hand.step(s,p,c['prefix'][-1]);raw=e._current;controls=session.context(e,raw);assert set(controls)=={75,76,105,106}
    def changed(field,value):
        v=list(raw.state.vector);v[field]=value;return replace(raw,state=replace(raw.state,vector=tuple(v)))
    probes={'other page':replace(raw,page='DELEGATED'),'additional unresolved cause':replace(raw,action_gaps=('another_gap',session.GAP)),
            'unowned relic':changed(32,-1),'slot capacity':changed(16,3),'changed target':changed(999,0),
            'changed potion':changed(17,0),'different current step':replace(raw,engine_steps=raw.engine_steps-1)}
    for k,v in probes.items():assert session.context(e,v) is None,k
    for aid in (70,71,80,81,223):
        assert not f.supported_actions[aid]
        try:s.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        except (ValueError,session.UnverifiedSemanticsError):pass
        else:raise AssertionError(('unsupported',aid))
    n=source.hand.step(s,f,75)
    try:s.step(76,frame_id=f.frame_id,action_version=f.action_version)
    except session.StaleFrameError:pass
    else:raise AssertionError('Reused old picker')
    assert n.state.vector[17]==0 and n.state.vector[18]==f.state.vector[18] and n.supported_actions[76]
    out=dict(signature=complete.interface_signature().state_sha256,source_ids=sorted(first),hand_ids=sorted(old),liquid_ids=sorted(liquid),
             overlapping_original_job_ids=[],genuine_menu=source.hand.legal(f),rejected_mutations=list(probes),rejected_inputs=[70,71,80,81,223],stale_frame_rejected=True)
    source.files.write(source.HERE/'replays'/out['signature']/'SCOPE_CHECK.json',out)
    print('OK',sorted(first),len(old),sorted(liquid),flush=True)
if __name__=='__main__':run()
