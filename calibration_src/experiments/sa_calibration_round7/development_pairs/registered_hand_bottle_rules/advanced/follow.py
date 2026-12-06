"""Verify every generated choice and Skip while a five-point Toy heal is still queued."""
from . import edition
from .. import source
from ..deferred.paired import convert
from ....ordinary_pairs.horn import cards
from ....background_native.offscreen_probe import RETAIL

def run(path):
    native=source.campaign.read(path);cfg=native['cfg']
    assert native['source']==RETAIL
    idx=cfg['index'];c=source.campaign.read(source.HERE/f'CASE_{idx}.json')
    e,s,f=source.replay(edition,c['job'],c['prefix'][:-1]);rows=native['rows'];names=e._source._backend.CARD_IDS
    for old in rows[:4]:
        a=convert(old['command']);before=f;f=source.step(s,f,a);assert not edition.checks.audit_transition(before,a,f)
    choice=rows[4];final=rows[5];menu=choice['menu'];ui=choice['witness']
    available=[names[int(x['parameters'][0])-1] for x in e._raw.choice_metadata['choices'] if x['kind_name']=='CARD']
    assert available==[x['id'] for x in menu['cards']] and source.legal(f)==[110,111,112,177]
    assert 'skip' in choice['rights'] and menu['skip_available'] and not f.action_gaps and f.policy_mask==f.supported_actions
    start=cards(e);before=f;oldhp=f.state.vector[0];cmd=choice['command']
    aid=177 if cmd=='skip' else 110+int(cmd.split()[1])
    f=source.step(s,f,aid);end=cards(e)
    issues=edition.checks.audit_transition(before,aid,f)+edition.checks.audit_frame(f)
    assert not issues,issues
    assert f.state.vector[0]==final['witness']['hp']==min(before.state.vector[1],oldhp+5) and final['screen']=='NONE'
    assert end[1:]==start[1:] and final['witness']['discard']==ui['discard'] and final['witness']['draw']==ui['draw']
    original_hand=ui['hand'];new_hand=final['witness']['hand']
    if aid==177:
        assert end[0]==start[0] and new_hand==original_hand
        gained=None
    else:
        assert end[0][:-1]==start[0] and new_hand[:-1]==original_hand
        got=end[0][-1];physical=new_hand[-1]
        assert names[got[0]-1]==available[aid-110]==physical[1] and got[4]==physical[3]==0
        assert got[1] not in {z[1] for stack in start[:3] for z in stack} and physical[0] not in {r['uuid'] for r in menu['cards']}
        gained=dict(id=physical[1],uuid=physical[0],model_instance=got[1],cost=got[4])
    return dict(signature=edition.interface_signature().state_sha256,retail=source.campaign.sha(path),installed_game=RETAIL,
                source=idx,available=available,used=cmd,action=aid,before=oldhp,after=f.state.vector[0],new_card=gained)

if __name__=='__main__':
    for idx in (9363,9743):
        for p in sorted(source.HERE.glob(f'GRID_{idx}_*.json')):
            result=run(p);source.campaign.write(edition.HERE/p.name.replace('GRID','FOLLOW'),result);print(p.name,result['after'],flush=True)
