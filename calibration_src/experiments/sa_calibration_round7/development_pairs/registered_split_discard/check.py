"""Seal the five original branches, four registered routes and explicit negative controls."""
from . import source,candidate
from ..registered_looter_terminal.audit import RETAIL,read_packed

def run():
    h=source.HERE;d=source.roster.d;sig=candidate.interface_signature().state_sha256
    rows=[];branches=[];native_hash=[]
    for i in (1165,6361,9091,9822,-9091):
        idx=abs(i);native_spec=f'{idx}_discard_110_172' if i<0 else f'{idx}_110_172'
        paired_spec=f'{idx}_105_110_172' if i<0 else native_spec
        a=h/f'ORIGINAL_{native_spec}.json';b=h/'paired'/sig/f'{paired_spec}.json';original=d.read(a);check=d.read(b)
        assert original['source']==RETAIL and original['status']=='settled' and check['source']==d.sha(a)
        assert d.sha(h/f'CASE_{idx}.json')==original['case'] and check['signature']==sig
        assert len(check['rows'])==len(original['rows']) and all(not q['differences'] for q in check['rows'])
        assert all(not r['gaps'] for r in check['rows'][-4:])
        branches.append(dict(index=idx,discard_fairy=i<0,rows=len(check['rows']),card_instances=check['instances'],
                             original=d.sha(a),paired=d.sha(b)))
        if i<0:
            start,after=original['rows'][-4:-2]
            assert start['command']=='potion discard 0' and start['screen']==after['screen']=='HAND_SELECT'
            assert start['belt']==['FairyPotion','Potion Slot'] and after['belt']==['Potion Slot','Potion Slot']
            for k in ('actors','hand','draw','discard','exhaust','hp','block','energy','held','gold','turn'):assert start[k]==after[k]
            continue
        old=source.record(idx)[1];r=h/'routes'/sig/f'{idx:04}.json';res=d.read(r)
        assert res['old']==res['same_prefix']==old['summary']['old'] and res['reason']=='loss' and res['semantic'] is None
        p=r.with_suffix('.json.gz');assert res['route']==d.sha(p)
        trace=read_packed(p);assert trace['determinism']['matched'] and trace['actions'][:res['old']]==old['inputs']
        assert res['actions']>res['old'] and res['floor']==(31 if idx==9091 else 16)
        if idx==9091:
            later=res['first_partial'];assert later['step']==305 and later['after']['page']=='PERMANENT_CARD_GRID'
        else:assert res['first_partial'] is None
        rows.append(dict(index=idx,old=res['old'],actions=res['actions'],floor=res['floor'],terminal=res['reason'],
                         later_partial=res['first_partial'],route=d.sha(p),source=old['source_route']))
    controls=d.read(h/'CONTROLS.json');assert controls['signature']==sig and len(controls['archived'])==4 and controls['altered_lineages_rejected']==6
    assert sum(s['rows'] for s in branches)==98
    d.write(h/'AUDIT.json',dict(signature=sig,original=RETAIL,branches=branches,old_routes=rows,controls=d.sha(h/'CONTROLS.json'),
        original_inputs_include_living_boss=True,paired_frames=98,routes_naturally_dead=4,routes_without_later_partial=3))
    d.write(h/'FILES.json',{str(z.relative_to(h)):d.sha(z) for z in sorted(h.rglob('*')) if z.is_file() and
                            z.name!='FILES.json' and '__pycache__' not in z.parts})
    print(sig,len(rows),sum(s['rows'] for s in branches),flush=True)
if __name__=='__main__':run()
