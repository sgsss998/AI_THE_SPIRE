"""Exercise every offered card's confirm/cancel and take a witnessed individual sacrifice."""
from argparse import ArgumentParser
from . import candidate
from .session import TIERS
from ...first import HERE,read,write,CARD,option_row
from ...automaton.verify import at,step
from experiments.wing_removal_640.session import current_deck

def run(card):
    q=read(HERE/'build_paths/panache-event.json')
    e,s,f=at(candidate,q['seed'],q['actions'][:-1])
    old=f
    aid=q['actions'][-1]
    f=step(s,f,aid)
    assert f.page=='PERMANENT_CARD_SHRINE_INTRO'
    for phase in ('PERMANENT_CARD_SHRINE_ACCEPT','PERMANENT_CARD_GRID'):
        f=step(s,f,110);assert f.page==phase
    baseline=current_deck(e)
    pick=e._r7_picker
    raw_rows=[]
    for j,pos in enumerate(pick.positions):
        aid=110+j
        cand=option_row(f.state.vector,aid)
        assert f.policy_mask==f.supported_actions and f.supported_actions[aid]
        assert int(cand[1])==baseline[pos][0] and int(cand[2])==baseline[pos][1]
        f=step(s,f,aid)
        assert f.page=='PERMANENT_CARD_PREVIEW' and f.supported_actions[172] and f.supported_actions[173]
        assert current_deck(e)==baseline and pick.selected==j
        f=step(s,f,173);assert f.page=='PERMANENT_CARD_GRID'
        raw_rows.append((aid,pos,CARD[baseline[pos][0]],baseline[pos][1],TIERS[e._source._backend.CARD_IDS[baseline[pos][0]-1]]))
    aid,pos,_,_,tier=next(row for row in raw_rows if row[2]==card)
    take=[110,110,aid,172,110]
    f=step(s,f,aid);f=step(s,f,172)
    assert f.page=='PERMANENT_CARD_LEAVE'
    assert current_deck(e)==baseline[:pos]+baseline[pos+1:]
    mx=81+10*(tier=='rare');hp=mx if tier in ('uncommon','rare') else 70+5*(tier=='common')
    assert f.state.vector[:3]==(hp,mx,61) and f.state.vector[12:15]==(1,1,1) and f.state.vector[17]==33
    f=step(s,f,110);assert f.state.vector[6]==5
    result=dict(source='panache-event.json',seed=q['seed'],edition=candidate.__name__,signature=candidate.interface_signature().metadata(),
        actions=q['actions']+take,offer_rows=raw_rows,tier=tier,chosen_pos=pos,card=card,original_deck=[dict(native=e._source._backend.CARD_IDS[c[0]-1],level=c[1],misc=c[2],bottled=bool(c[3])) for c in baseline],after_hp=f.state.vector[:3],original_commit=e._r7_picker is None)
    write(HERE/'build_paths/bonfire'/(card+'.json'),result);print('paid',card,tier,len(raw_rows),f.state.vector[:3],flush=True)
if __name__=='__main__':
    a=ArgumentParser();a.add_argument('card');m=a.parse_args();run(m.card)
