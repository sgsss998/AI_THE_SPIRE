"""Normalize the original ID of DrawCardNextTurnPower only when its actual count matches."""
from functools import lru_cache
from types import SimpleNamespace
from ..following_combat.children import DRAW_NEXT
from ..original_predator_power import audit

@lru_cache
def rules():
    evidence=audit.campaign.files.read(audit.HERE/'RESULT.json')['rules']
    assert evidence['original']==audit.retail.RETAIL and evidence['inspector']==audit.retail.digest(audit.HERE/'PowerNames.java')
    assert ['ID','Draw Card'] in evidence['symbols']
    assert ['Predator.use','com.megacrit.cardcrawl.powers.DrawCardNextTurnPower'] in evidence['symbols']
    assert ['DrawCardNextTurnPower.atStartOfTurnPostDraw','com.megacrit.cardcrawl.actions.common.DrawCardAction'] in evidence['symbols']
    return evidence

def equivalent(diff,snap,frame):
    if not diff or not frame.state.vector[7]:return False
    native,sim=diff['original'],diff['model']
    if 'drawcardnextturn' not in sim or 'drawcard' in sim or 'drawcardnextturn' in native:return False
    game=snap['raw']['game_state']
    combat=game.get('combat_state') or {}
    values=[p['amount'] for p in combat.get('player',{}).get('powers',[]) if p['id']=='Draw Card']
    amount=sim['drawcardnextturn']
    if values!=[amount] or amount!=frame.state.vector[DRAW_NEXT] or amount<=0:return False
    renamed=dict(sim)
    renamed['drawcard']=renamed.pop('drawcardnextturn')
    return renamed==native and bool(rules())

def wrap(methods):
    def decoded(game,frame,engine):
        native,model=methods.decoded(game,frame,engine)
        label='all_player_powers'
        if label in native and label in model and equivalent(
            {'original':native[label],'model':model[label]}, {'raw':{'game_state':game}}, frame):
            powers=dict(model[label])
            powers['drawcard']=powers.pop('drawcardnextturn')
            model=dict(model,all_player_powers=powers)
        return native,model
    def comparator(sig):
        parent=methods.make_comparator(sig)
        def check(e,f,snap):
            raw=parent(e,f,snap)
            if equivalent(raw.get('all_player_powers'),snap,f):
                return {k:v for k,v in raw.items() if k!='all_player_powers'}
            return raw
        return check
    return SimpleNamespace(**dict(vars(methods),decoded=decoded,make_comparator=comparator))
