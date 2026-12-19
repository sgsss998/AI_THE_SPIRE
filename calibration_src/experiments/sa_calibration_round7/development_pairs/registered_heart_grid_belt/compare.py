"""Verify all displayed deck positions and rights on the original and signed model, including discard then cancel."""
from . import source,original,replay,edition
from ..campfire_inventory.compare import current_deck
from ...background_native.offscreen_probe import RETAIL

def run(name):
    p=source.HERE;s=source.read();real=source.campaign.read(p/f'RETAIL_{name}.json')
    assert real['source']==RETAIL
    e,session,f=replay.opened(edition);ids=e._source._backend.CARD_IDS
    output=[];bad=[]
    for k,r in enumerate(real['rows']):
        v=f.state.vector;pos=current_deck(e);mask={n for n,b in enumerate(f.supported_actions) if b}
        wanted=[(c[1],c[2]) for c in r['deck']]
        assert [(ids[c[0]-1],c[1]) for c in pos]==wanted
        assert (r['hp'],r['max_hp'],r['gold'])==v[:3]
        if r['screen']=='GRID':
            picker=e._r7_picker
            assert list(picker.positions)==r['shown'] and all(not p[1] for p in r['belt'])
            expected={173}|{105+i for i,b in enumerate(r['belt']) if b[2]}
            expected|={172} if r['confirm'] else set(range(110,110+len(r['shown'])))
            if f.policy_mask is None or mask!=expected or f.action_gaps:
                bad.append(dict(index=k,target=r.get('target'),expected=sorted(expected),actual=sorted(mask),gaps=f.action_gaps))
            if r['confirm']:
                assert picker.positions[picker.selected]==r['selected'][0] if r['selected'] else picker.selected is not None
        held=[b[0]=='PowerPotion' for b in r['belt']]
        if held!=[bool(t) for t in v[17:19]]:bad.append(dict(index=k,held=held,model=list(v[17:19])))
        cmd=r.get('target');action=None
        if cmd is not None:
            if cmd=='smith':action=111
            elif cmd in ('back','undo'):action=173
            elif cmd=='confirm':action=172
            elif cmd.startswith('slot'):action=110+int(cmd[4:])
            else:action=105
        output.append(dict(original=cmd,action=action,page=f.page,rights=sorted(mask),belt=list(v[17:19]),gaps=f.action_gaps))
        if action is not None:
            if action not in mask:
                bad.append(dict(index=k,unusable_action=action));break
            f=replay.step(session,f,action)
    out=dict(name=name,signature=edition.interface_signature().state_sha256,source=source.campaign.sha(p/f'RETAIL_{name}.json'),
             physical_position=real['physical_upgraded_position'],states=output,first_difference=bad[0] if bad else None,all_differences=bad)
    source.campaign.write(p/f'PAIR_{name}.json',out);print(name,out['first_difference'],flush=True)
    assert not bad
if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or original.PLANS:run(name)
