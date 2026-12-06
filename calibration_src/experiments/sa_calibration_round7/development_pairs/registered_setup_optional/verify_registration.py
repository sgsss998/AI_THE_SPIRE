"""Bind all receipts to the tested edition and distinguish original branch controls from full natural routes."""
import gzip,hashlib,json
from . import source,edition,session
from ..following_combat.capture import replay
from ...background_native.offscreen_probe import RETAIL

def run():
    p=source.HERE;sig=edition.interface_signature();assert sig.actions==224 and sig.observation_dimension==3652
    rows=[];groups=[];aux=[];branches=[]
    for i in source.CASES:
        job,row,prefix=source.case(i);natural=source.campaign.read(p/f'NATURAL_{i}.json')
        assert natural['signature']==sig.state_sha256 and natural['route_sha256']==source.campaign.sha(p/f'ROUTE_{i}.json.gz')
        assert natural['registered_steps']==len(prefix) and natural['inputs']>len(prefix) and not natural['incomplete']
        if i!=1504:assert natural['outcome']=='loss'
        for choice in ((0,1,2,3) if i==1504 else (-1,)):
            pair=source.campaign.read(p/f'PAIR_{i}_{choice}.json');q='CAUSAL_LIQUID_'+str(choice) if i==1504 else 'RETAIL_'+str(i)+'_'+str(choice)
            assert pair['signature']==sig.state_sha256 and pair['retail']==source.campaign.sha(p/(q+'.json'))
            assert pair['original_jar']==RETAIL
            groups.append(len(pair['states']));aux.extend(dict(index=i,**a) for a in pair['non_action_corpse_power_displays'])
            branches.append(dict(index=i,alternative=choice,frames=len(pair['states'])))
        rows.append({k:natural[k] for k in ('index','seed','registered_steps','outcome','rung','inputs','remaining','incomplete')})
    for n in ('','_ACROBATICS','_SURVIVOR'):
        q=source.campaign.read(p/('PAIRED_FOLLOW_738'+n+'.json'))
        assert q['source']==source.campaign.sha(p/('RETAIL_FOLLOW_738'+n+'.json')) and q['signature']==sig.state_sha256
        groups.append(len(q['checks']))
    assert source.campaign.read(p/'NEGATIVES.json')['signature']==sig.state_sha256
    summary=dict(signature=sig.metadata(),core=session.__name__.removesuffix('.session')+'.core_entry.wrap(parent)',
        outcomes=rows,matched_original_frames=sum(groups),branches=branches,other_compared_serious_displays=aux)
    source.campaign.write(p/'SUMMARY.json',summary)
    print(sig.state_sha256,sum(groups),len(aux),rows,flush=True)
if __name__=='__main__':run()
