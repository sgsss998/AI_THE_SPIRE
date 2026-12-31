"""Replay every observed purse, card, bowl and bottle choice from both original problem paths."""
from . import original
from ... import campaign, returned_shop_and_bowl_rewards as edition
from ..following_combat.capture import replay,step
from ..elite_modifiers.paired_orders import REWARDS,POTIONS,NATIVE_IDS
from ..discovery_mechanics.compare_bowl import norm
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ...wall.verify import legal
from ...background_native.offscreen_probe import RETAIL

def compare(case):
    idx,label,_=case
    path=original.HERE/f'RETAIL_{idx}_{label}.json'
    source=campaign.read(path)
    start=campaign.read(original.SOURCE/f'UNRESOLVED_{idx}.json')
    assert source['source']==RETAIL and source['source_job']==start['job'] and source['fixture_sources']['OrdinaryOffer.java']==campaign.sha(original.HERE/'OrdinaryOffer.java')
    e,s,f=replay(edition,start['job'],start['actions'])
    names=e._source._backend.CARD_IDS
    out=[]
    for row in source['rows']:
        v=f.state.vector
        assert f.page==row['screen'] and v[3]==row['floor'] and f.policy_mask==f.supported_actions and not f.action_gaps,(idx,label,f.page,f.action_gaps)
        keys=legal(f)
        options=[];cards=[];aids=[]
        for a in keys:
            if not 110<=a<170:continue
            k=322+6*(a-110)
            if v[k]==1:
                name=names[int(v[k+1])-1]
                cards.append([name,int(v[k+2])]);options.append(norm(name)+'+'*int(v[k+2]))
            else:options.append(REWARDS[int(v[k])])
            aids.append(a)
        assert cards==row['cards'] and options==[norm(x) for x in row['options']]
        assert list(v[:3])==[row['hp'],row['max_hp'],row['gold']] and [[names[k-1],up] for k,up in deck(v)]==row['deck']
        assert [norm(NATIVE_IDS.get(REL[k],REL[k])) for k,n in relics(v)]==[norm(x) for x in row['relics']]
        assert [POTIONS[k] if k else 'Potion Slot' for k in v[17:17+int(v[16])]]==row['belt']
        assert [[70+j in keys,105+j in keys] for j in range(int(v[16]))]==row['rights']
        out.append(dict(page=f.page,menu=row['options'],belt=row['rights'],hp=list(v[:3]),choice=row.get('sent')))
        cmd=row.get('sent')
        if cmd:
            if cmd.startswith('potion'):a=(70 if 'use' in cmd else 105)+int(cmd.split()[2])
            else:a=aids[int(cmd.split()[1])]
            f=step(s,f,a)
    return dict(index=idx,branch=label,original=campaign.sha(path),states=out)
if __name__=='__main__':
    results=[compare(case) for case in original.CASES]
    campaign.write(original.HERE/'CHECKED.json',dict(signature=edition.interface_signature().state_sha256,
            game=RETAIL,states=sum(len(r['states']) for r in results),cases=results))
    print(len(results), sum(len(r['states']) for r in results),flush=True)
