"""Play each actual post-turn choice on the matching physical card and compare full state and hidden RNG."""
from . import source,edition,session,position
from ..act_two_registered_grids.paired import fork_test
from ..registered_louse_choke import original as names
from ...background_native.offscreen_probe import RETAIL
from ...shop_range.audit import REL
MON={'Repulsor':'REPULSOR','Spiker':'SPIKER','Exploder':'EXPLODER'}
POWER={'Poison':'POISON','Thorns':'THORNS','Weakened':'WEAK','CorpseExplosionPower':'CORPSE_EXPLOSION','Corpse Explosion':'CORPSE_EXPLOSION'}
PLAYER={'IntangiblePlayer':'status_intangible','Energized':'status_energized','Noxious Fumes':'status_noxious_fumes'}
ENCODED_NONE=session.battle.schema()['enums']['Intent']['NONE']+1
def compare(e,f,r):
    assert not edition.checks.audit_frame(f)
    snap=source.snapshot(e,f);v=f.state.vector;raw=position.read(e);physical=snap['rows']['rows'];ids=snap['names']
    assert (list(v[:3]),int(v[900]),int(v[901]),int(v[902])+1)==([r['hp'],r['maximum'],r['gold']],r['block'],r['energy'],r['turn'])
    assert {k:int(v[session.FIELD[field]]) for k,field in PLAYER.items() if v[session.FIELD[field]]}==r['powers']
    inv={name:wire for wire,name in REL.items()}
    assert r['held']==[[names.cards.paired.native_relic(inv[k]),int(n)-1] for k,n in snap['relics']]
    for wire in ('ai','card','shuffle'):assert list(map(int,r['hidden'][wire]))==raw[wire],(wire,r['hidden'][wire],raw[wire])
    groups=[*snap['piles'][:3],snap['exhaust']];piles={}
    for k,group in zip(('hand','discard','draw','exhaust'),groups):
        piles[k]=[[ids[c[0]-1],int(c[2])] for c in group]
        assert piles[k]==[c[:2] for c in r[k]],(k,piles[k],r[k])
    objects=[]
    for j,(m,n) in enumerate(zip(physical,r['actors'])):
        assert (m['id'],m['hp'],m['max'],m['block'],m['targetable'])==(MON[n['id']],n['hp'],n['maximum'],n['block'],not n['gone']),(m,n)
        z=session.ROWS(v)[j];powers={POWER[k]:v for k,v in n['powers'].items() if k!='Explosive'}
        assert m['powers']==powers and all(z[off]==powers.get(k,0) for k,off in session.battle.STATUS.items()),(m,n,z)
        assert int(v[3652+j])==n['powers'].get('Explosive',0)
        assert n['intent']=='NONE' and int(z[7])==(ENCODED_NONE if not n['gone'] else 0)
        hm=raw['rows'][j]['move_name'];hm_native=r['hidden']['actors'][j]['move']
        assert dict(REPULSOR_REPULSE=1,REPULSOR_BASH=2,SPIKER_CUT=1,SPIKER_SPIKE=2,EXPLODER_SLAM=1,EXPLODER_EXPLODE=2)[hm]==hm_native
        objects.append(dict(slot=j,name=m['id'],hp=m['hp'],block=m['block'],powers=powers,shown=n['intent'],real_move=hm,countdown=int(v[3652+j])))
    assert not f.action_gaps and f.supported_actions==f.policy_mask
    return dict(hp=int(v[0]),block=int(v[900]),energy=int(v[901]),objects=objects,piles=piles,menu=snap['public'],rng={k:raw[k] for k in ('ai','shuffle','card')})
def run_branch(e,s,f,a,file):
    doc=source.campaign.read(file);after=source.step(s,f,a)
    assert not edition.checks.audit_transition(f,a,after) and not edition.checks.audit_frame(after)
    if a==170:
        assert doc['rows'][-1].get('rewards') and after.page=='COMBAT_REWARD' and not after.action_gaps,(after.page,after.action_gaps)
        return dict(action=a,page=after.page,rewards=doc['rows'][-1]['rewards'],hp=int(after.state.vector[0]),gold=int(after.state.vector[2]),allowed=source.inventory(e,after)['public'] if after.state.vector[7] else [j for j,b in enumerate(after.supported_actions) if b])
    out=compare(e,after,doc['rows'][-1]);return dict(action=a,page=after.page,after=out)
def run():
    h=source.HERE;job,acts=source.inputs();e,s,f=source.replay(edition,job,acts[:-1])
    doc=source.campaign.read(h/'RETAIL_end.json');assert doc['peer']==source.campaign.sha(h/'peer.py') and doc['source']==RETAIL and doc['rows'][1]['energy']==6
    before=compare(e,f,doc['rows'][0]);a=acts[-1];post=source.step(s,f,a)
    assert not edition.checks.audit_transition(f,a,post)
    after=compare(e,post,doc['rows'][1]);positions=[k for k,m in enumerate(doc['rows'][1]['actors']) if not m['gone']]
    native=[170]
    for j,card in enumerate(doc['rows'][1]['hand']):
        if card[3]:
            if card[0] in ('Neutralize','Corpse Explosion'):native.extend((p+1)*10+j for p in positions)
            elif card[0] in ('Backflip','Defend_G'):native.append(j)
            else:raise AssertionError(card)
    assert sorted(native)==after['menu']==[1,3,4,20,22,170]
    branches=[]
    for aid in after['menu']:
        file=h/f'RETAIL_{aid}.json';d=source.campaign.read(file)
        assert d['source']==RETAIL and d['peer']==doc['peer'] and d['fixture_sources']==doc['fixture_sources'] and d['rows'][1]['energy']==6
        branches.append(fork_test(run_branch,e,s,post,aid,file))
    source.campaign.write(h/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,source=source.campaign.sha(h/'CASE.json'),before=before,after=after,branches=branches))
    print(after['menu'],[(b['action'],b['page']) for b in branches],flush=True)
if __name__=='__main__':run()
