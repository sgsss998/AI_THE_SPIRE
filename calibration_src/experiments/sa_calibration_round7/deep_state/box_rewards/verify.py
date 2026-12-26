from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ..endgame_search.tournament import HERE as SEARCH,read,write,at,step
from ..gremlin_leader.original import execute
from ...episode import option_row
from . import candidate,with_implant as ed,session
HERE=Path(__file__).resolve().parent

def run():
    q=read(SEARCH/'blue-route-140.json');seed=q['seed'];line=q['actions']
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(seed,ascension=20,final_act=True)
    olde=candidate.make_engine();olds=candidate.make_session(olde);old=olds.reset(seed,ascension=20,final_act=True)
    samples=[];previous=False
    for i,a in enumerate(line):
        old=step(olds,old,a);f=step(s,f,a)
        v=f.state.vector;w=old.state.vector
        different=[j for j,(one,two) in enumerate(zip(v,w)) if one!=two]
        if different:
            assert v[993]==session.MASS and v[7] and v[22]==w[22]+1 and v[1763]==w[1763]+1
            expected_pos=706+2*int(w[22]);assert different==[22,expected_pos,1763] and v[expected_pos]==session.PARASITE
            assert f.supported_actions==old.supported_actions and session.base.game.deck(v)==session.base.game.deck(w)+((session.PARASITE,0),)
        if bool(different)!=previous:
            samples.append(dict(step=i+1,floor=int(v[3]),changed=different,old_deck=int(w[22]),new_deck=int(v[22])))
        previous=bool(different)
    assert len(samples)==2 and f.page=='COMBAT_REWARD' and f.state.vector==old.state.vector
    assert {i for i,b in enumerate(f.supported_actions) if b}=={110,111,171}
    results=[]
    for mode in ('gold','card','leave'):
        engine,ss,ff=at(ed,seed,line);v=ff.state.vector;before=session.base.game.deck(v)
        aid=171 if mode=='leave' else next(i for i,b in enumerate(ff.supported_actions) if b and (row:=option_row(v,i)) and row[0]==(4 if mode=='gold' else 15))
        ff=step(ss,ff,aid)
        if mode=='gold':assert ff.state.vector[2]==v[2]+10 and session.base.game.deck(ff.state.vector)==before
        if mode=='card':
            row=option_row(ff.state.vector,110);assert row[0]==1 and row[5]
            ff=step(ss,ff,110);assert session.base.game.deck(ff.state.vector)==before+((row[1],row[2]),)
        if mode=='leave':assert ff.state.vector[6]==5
        results.append(dict(route=mode,action=aid,after_gold=ff.state.vector[2],after_deck=int(ff.state.vector[22]),page=ff.page))
    classes=('relics.PandorasBox','monsters.beyond.WrithingMass','actions.unique.AddCardToDeckAction','vfx.cardManip.ShowCardAndObtainEffect','cards.SoulGroup','cards.Soul')
    original=dump(classes)
    hooks=sorted(original[classes[0]]);assert not any('onVictory' in name or 'changeNumber' in name or 'onObtainCard' in name for name in hooks)
    turn=original[classes[1]]['takeTurn()V'];assert any('LDC Parasite' in z for z in turn) and any('AddCardToDeckAction.<init>' in z for z in turn)
    assert any('ShowCardAndObtainEffect.<init>' in z for z in original[classes[2]]['update()V'])
    assert any('SoulGroup.obtain' in z for z in original[classes[3]]['update()V'])
    assert any('Soul.obtain' in z for z in original[classes[4]]['obtain(Lcom/megacrit/cardcrawl/cards/AbstractCard;Z)V'])
    live=execute(HERE/'RetailPermanent.java','RetailPermanent',('cards.Soul','cards.curses.Parasite'))
    assert 'PARASITE\told,new' in live
    write(HERE/'RESULT.json',dict(seed=seed,original_signature=RETAIL,original_pandora_methods=hooks,card_effect_order=classes[1:],
          original_soul_appends_exact_entity=True,first_and_last_difference=samples,settlements=results,normal_prefix=len(line)))
    print(samples,results,flush=True)
if __name__=='__main__':run()
