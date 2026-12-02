"""Compare original and simulator positions, physical cards, next targets, energy and every reopened action."""
from . import source,edition,original,session
from ..act_two_registered_grids.paired import fork_test
from ..registered_enemy_exits import paired as old
from ..bowl_doll_followups import paired as names
from ...background_native.offscreen_probe import RETAIL
from ...shop_range.audit import REL
import sys
MON={'FuzzyLouseNormal':'RED_LOUSE','FuzzyLouseDefensive':'GREEN_LOUSE'}
POW={'Curl Up':'CURL_UP','Weakened':'WEAK','Poison':'POISON','Strength':'STRENGTH','Choked':'CHOKED'}
PLAYER={'Noxious Fumes':'status_noxious_fumes','Weakened':'status_weak','Dexterity':'status_dexterity','Draw Card':'status_draw_card_next_turn','Buffer':'status_buffer'}
def check(e,f,r,initial):
    v=f.state.vector;state=source.inventory(e,f);rr=state['rows']['rows'];raw=state['raw_rows']
    assert state['rows']['physical_order']==list(range(len(rr))) and len(rr)==len(r['actors'])
    assert list(v[:3])==[r['hp'],r['maximum'],r['gold']] and list(v[900:903])==[r['block'],r['energy'],r['turn']-1]
    actual={q:v[session.FIELD[k]] for q,k in PLAYER.items() if v[session.FIELD[k]]}
    assert actual==r['player_powers'],(actual,r['player_powers'])
    inv={n:k for k,n in REL.items()};assert [[names.native_relic(inv[k]),int(n)-1] for k,n in state['relics']]==r['held']
    public=session.ROWS(v);objects=[]
    for j,(sim,n) in enumerate(zip(rr,r['actors'])):
        powers={POW[k]:x for k,x in n['powers'].items()}
        assert (sim['id'],sim['hp'],sim['max'],sim['block'],sim['targetable'])==(MON[n['name']],n['hp'],n['max'],n['block'],not n['gone']),(j,sim,n)
        assert public[j][:4]==(session.battle.MONSTERS[sim['id']]+1,n['hp'],n['max'],n['block']) and bool(public[j][6])!=n['gone']
        for k,off in session.battle.STATUS.items():assert public[j][off]==powers.get(k,0),(j,k,public[j][off],powers)
        physical_extra={}
        if sim['powers']!=powers:
            assert n['gone'] and not n['hp'] and not n['block'] and not powers and sim['powers']==initial[j]['powers'],(j,sim,n)
            physical_extra=sim['powers']
        objects.append(dict(pos=j,id=sim['id'],hp=sim['hp'],block=sim['block'],powers=powers,internal_remaining=physical_extra))
    groups=[*state['piles'][:3],original.cards.reader().exhaust(e._source._env)]
    piles={}
    for k,pile in zip(('hand','discard','draw','exhaust'),groups):
        cards=[[state['names'][c[0]-1],int(c[2])] for c in pile]
        assert cards==[c[:2] for c in r[k]],(k,cards,[c[:2] for c in r[k]])
        piles[k]=cards
    assert not f.action_gaps and f.policy_mask==f.supported_actions and not edition.checks.audit_frame(f)
    return dict(page=f.page,stats=list(v[:3]),energy=int(v[901]),objects=objects,piles=piles,public=source.legal(f))
def branch(e,s,f,a):
    result=source.step(s,f,a)
    assert not edition.checks.audit_frame(result) and not edition.checks.audit_transition(f,a,result)
    return dict(action=a,next=result.page,gaps=result.action_gaps,hp=result.state.vector[0],bindings=source.legal(result))
def run(i):
    q=source.HERE/f'RETAIL_{i}.json';d=source.campaign.read(q)
    assert d['source']==RETAIL and d['peer']==source.campaign.sha(source.HERE/'peer.py') and d['fixture_sources']['ChokeRoom.java']==source.campaign.sha(source.HERE/'ChokeRoom.java')
    job,old,_=source.register()[i];e,s,f=source.before(i,edition);states=[];clones=[]
    moves=[old['actions'][-1],original.FOLLOW[i]][:len(d['rows'])-1]
    for j,r in enumerate(d['rows']):
        states.append(check(e,f,r,d['inputs']['actors']))
        if j==1:
            dead={k for k,n in enumerate(r['actors']) if n['gone']}
            allowed=source.legal(f);assert set(allowed)=={b.policy_id for b in e._raw.bindings}
            assert not any(10<=a<60 and (a-10)//10 in dead for a in allowed)
            for a in allowed:clones.append(fork_test(branch,e,s,f,a))
        if j<len(moves):
            a=moves[j];assert original.cards.command(a)==r['cmd'];b=f;f=source.step(s,f,a)
            assert not edition.checks.audit_transition(b,a,f)
    source.campaign.write(source.HERE/f'PAIR_{i}.json',dict(signature=edition.interface_signature().state_sha256,source=source.campaign.sha(q),states=states,clones=clones))
    print(i,len(clones),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else source.TARGETS:run(i)
