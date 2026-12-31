"""Check each original physical monster, the immediately following card and all public targets."""
import sys
from . import source,session,edition,original
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired as items
from ..act_two_registered_grids.paired import fork_test
from ...shop_range.audit import REL

IDS={'FuzzyLouseNormal':'RED_LOUSE','FuzzyLouseDefensive':'GREEN_LOUSE','FungiBeast':'FUNGI_BEAST','Looter':'LOOTER','SlaverBlue':'BLUE_SLAVER'}
POWERS={'Spore Cloud':'SPORE_CLOUD','Curl Up':'CURL_UP','Weakened':'WEAK','Strength':'STRENGTH','Vulnerable':'VULNERABLE','Thievery':'THIEVERY'}

def compare(e,f,r,inherited):
    v=f.state.vector;state=source.inventory(e,f);ss=state['rows']['rows'];base=session.battle.r3.ordinary.rows(v);expected=[]
    assert len(ss)==len(r['actors']) and state['rows']['physical_order']==list(range(len(ss)))
    named=lambda group:[[state['names'][x[0]-1],x[2]] for x in group]
    groups=[*state['piles'][:3], original.reader().exhaust(e._source._env)]
    piles={}
    for k,pile in zip(('hand','discard','draw','exhaust'),groups):
        piles[k]=named(pile)
        assert piles[k]==[c[:2] for c in r[k]],(k,piles[k],r[k])
    uuids=[c[2] for k in piles for c in r[k]]
    assert len(set(uuids))==len(uuids)
    assert list(v[:3])==[r['hp'],r['maximum'],r['gold']] and int(v[901])==r['energy'] and int(v[900])==r['block'] and int(v[902])+1==r['turn']
    inv={n:k for k,n in REL.items()}
    assert [[items.native_relic(inv[k]),int(n)-1] for k,n in state['relics']]==r['held']
    for j,(sim,m) in enumerate(zip(ss,r['actors'])):
        powers={POWERS[k]:a for k,a in m['powers'].items()}
        assert (sim['id'],sim['hp'],sim['max'],sim['block'],sim['targetable'])==(IDS[m['name']],m['hp'],m['max'],m['block'],not m['gone']),(j,sim,m)
        residual=None
        if sim['powers']!=powers:
            assert j in inherited and not sim['hp'] and not sim['block'] and not sim['targetable'] and not powers and sim['powers']==inherited[j],(j,sim,m)
            residual=dict(sim['powers'])
        z=base[j];assert z[:4]==(session.battle.MONSTERS[sim['id']]+1,m['hp'],m['max'],m['block']) and bool(z[6])!=m['gone']
        for k,off in session.battle.STATUS.items():assert z[off]==powers.get(k,0),(r.get('cmd'), j, k, z[off], powers, sim, state['raw_rows'][j][off])
        expected.append(dict(position=j,name=m['name'],hp=m['hp'],block=m['block'],targetable=not m['gone'],powers=powers,internal_prior_corpse=residual))
    assert not f.action_gaps and f.policy_mask==f.supported_actions
    return dict(page=f.page,engine_step=f.engine_steps,objects=expected,allowed=source.legal(f),hand=named(state['piles'][0]),piles=piles,energy=int(v[901]))

def run(i):
    h=source.HERE;file=h/f'RETAIL_{i}.json';doc=source.campaign.read(file)
    settled=h/f'FADED_{i}.json';later=source.campaign.read(settled)
    prior=any(not m['hp'] for m in doc['inputs']['actors'])
    assert later['source_fast']==source.campaign.sha(file) and later['source']==RETAIL and later['peer']==source.campaign.sha(h/('prior_peer.py' if prior else 'fade_peer.py'))
    assert doc['source']==RETAIL and doc['case']==source.campaign.sha(h/'cases'/f'{i}.json') and doc['peer']==source.campaign.sha(h/('prior_peer.py' if prior else 'native_peer.py'))
    assert doc['fixture_sources']['CurlRoom.java']==source.campaign.sha(h/'CurlRoom.java')
    job,old,_=source.register()[i];e,s,f=source.replay(edition,job,old['actions'][:-1])
    moves=[old['actions'][-1],original.FOLLOW[i]];states=[];branches=[]
    for j,row in enumerate(later['rows']):
        states.append(compare(e,f,row,{k:m['powers'] for k,m in enumerate(doc['inputs']['actors']) if not m['hp']}))
        if j==1:
            blocked={k for k,m in enumerate(row['actors']) if m['gone']}
            b=dict((r.policy_id,r.simulator_id) for r in e._raw.bindings)
            assert source.legal(f)==sorted(b)
            assert not any((10<=a<60 and a//10-1 in blocked) or (75<=a<100 and (a-75)//5 in blocked) for a in b)
            for a in source.legal(f):branches.append(fork_test(clone,e,s,f,a))
        if j<len(moves):
            a=moves[j];assert row['cmd']==original.command(a) and row['card'][:2]==states[-1]['hand'][a%10]
            before=f;f=source.step(s,f,a)
            assert not edition.checks.audit_transition(before,a,f)
        assert not edition.checks.audit_frame(f)
    out=h/'paired';out.mkdir(exist_ok=True);source.campaign.write(out/f'{i}.json',dict(index=i,signature=edition.interface_signature().state_sha256,
        original=source.campaign.sha(file),settled=source.campaign.sha(settled),states=states,actions=moves,clones=branches))
    print(i,len(branches),flush=True)

def clone(e,s,f,a):
    before=e._raw;post=source.step(s,f,a)
    assert not edition.checks.audit_frame(post) and not edition.checks.audit_transition(f,a,post)
    assert e._raw.engine_steps>=before.engine_steps and post.state.vector[0]>=0
    return dict(action=a,before=before.packet_sha256,after=e._raw.packet_sha256,next=post.page,gaps=post.action_gaps,
                hp=post.state.vector[0],objects=[list(r[:10]) for r in session.battle.r3.ordinary.rows(post.state.vector) if r[0]])
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else original.FOLLOW:run(i)
