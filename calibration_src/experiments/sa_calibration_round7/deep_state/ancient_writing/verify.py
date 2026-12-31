from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from ..gremlin_leader.original import execute
from ..endgame_search.tournament import HERE as SEARCH,at,step,read,write
from ...event_results.session import relics,deck
from . import candidate as ed
from .session import grid
HERE=Path(__file__).resolve().parent

def one(j):
    q=read(SEARCH/'early_keys'/'after-f18-140.json');e,s,f=at(ed,q['seed'],q['actions']);v=f.state.vector
    assert f.page=='PERMANENT_CARD_GRID' and [a for a,b in enumerate(f.supported_actions) if b]==list(range(110,132))
    assert v[2684:2706]==tuple(range(204,226)) and len(deck(v))==23
    position=j+1;card=deck(v)[position];g=step(s,f,110+j)
    assert g.page=='PERMANENT_CARD_LEAVE' and deck(g.state.vector)==deck(v)[:position]+deck(v)[position+1:]
    assert g.state.vector[:6]==v[:6] and g.state.vector[12:22]==v[12:22] and relics(g.state.vector)==relics(v)
    h=step(s,g,110);assert h.state.vector[6]==5 and h.state.vector[12:15]==(1,1,1)
    return dict(action=110+j,position=position,card=card,remaining=len(deck(h.state.vector)))

def run():
    java=execute(HERE/'RetailPurge.java','RetailPurge',('cards.CardGroup','cards.green.Strike_Green'))
    assert 'ANCIENT\t3 exact targets' in java
    classes=('events.city.BackToBasics','screens.select.GridCardSelectScreen','shop.StorePotion')
    code=dump(classes);opening='\n'.join(code[classes[0]]['buttonEffect(I)V']);settlement='\n'.join(code[classes[0]]['update()V'])
    assert 'CardGroup.getPurgeableCards' in opening and 'CardGroup.getGroupWithoutBottledCards' in opening
    assert 'GridCardSelectScreen.open(Lcom/megacrit/cardcrawl/cards/CardGroup;ILjava/lang/String;Z)V' in opening
    assert 'CardGroup.removeCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V' in settlement
    store=code[classes[2]]['purchasePotion()V'];assert any('LDC Sozu' in x for x in store[:3]) and any(x.endswith('RETURN') for x in store[:11])
    with ProcessPoolExecutor(2) as pool:rows=list(pool.map(one,range(22)))
    q=read(SEARCH/'early_keys'/'after-f18-140.json');e,s,f=at(ed,q['seed'],q['actions'][:331]);clicks=[]
    for action in (118,119,120):
        before=f;f=step(s,f,action)
        assert before.state.vector==f.state.vector and before.supported_actions==f.supported_actions and before.engine_steps==f.engine_steps
        clicks.append(action)
    result=dict(seed=q['seed'],game_signature=RETAIL,public_prefix=len(q['actions']),total_deck=23,all_22_selectable=rows,
                original_three_filters=('Necronomicurse','CurseOfTheBell','AscendersBane'),original_real_objects_checked=3,
                duplicate_in_original_probe=True,shop_sozu_clicks_with_unchanged_gold_belt_stock=clicks)
    write(HERE/'RESULT.json',result);print(len(rows),clicks,flush=True)
if __name__=='__main__':run()
