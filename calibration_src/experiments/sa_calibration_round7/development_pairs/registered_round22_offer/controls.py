"""Bind the occupied potion to its physical slot on the original three-Sentry reward screen."""
from types import SimpleNamespace
from .session import offer,SENTRY

def binding(f,e,row):
    if getattr(f,'offer_phase','')!='open' or f.done or f.action_gaps:return
    w=offer.active(e,f)
    s=row['before']['raw'];g=s['game_state'];b=g.get('combat_state') or {}
    v=f.state.vector
    if (not w or not w.certified or w.kind!='SKILL' or g['screen_type']!='CARD_REWARD'
            or len(g['potions'])!=2 or [m['id'] for m in b.get('monsters',[])]!=['Sentry']*3
            or not all(not m['is_gone'] and m['current_hp']==v[994+j*52] for j,m in enumerate(b['monsters']))
            or v[993:1149:52]!=(SENTRY,)*3 or offer.old.POT.get(w.wire)!='COLORLESS_POTION'
            or 'potion' not in s['available_commands']):return
    ui=g['screen_state'];bottle=g['potions'][w.slot]
    if (bottle['id']!='ColorlessPotion' or not (bottle['can_use'] and bottle['can_discard'])
            or g['potions'][1-w.slot]['id']!='Potion Slot' or not ui.get('skip_available')
            or tuple(c['id'] for c in ui['cards'])!=w.offered or len({c['uuid'] for c in ui['cards']})!=3
            or f.policy_mask!=f.supported_actions or set(row['legal'])!=w.bottle()|w.choices()
            or {a for a,v in enumerate(f.supported_actions) if v}!=set(row['legal'])):return
    return {70+w.slot:'potion use '+str(w.slot),105+w.slot:'potion discard '+str(w.slot)}

def wrap(parent):
    def forward(r,f,e):
        matched=binding(f,e,r)
        if matched and r['aid'] in matched and matched[r['aid']]==r['command']:
            return r['aid'],dict(original_slot=r['aid']-(70 if r['aid']<75 else 105),potion='ColorlessPotion')
        return parent.original_action(r,f,e)
    def reverse(a,r,f,e):
        matched=binding(f,e,r)
        return matched[a] if matched and a in matched else parent.model_to_original(a,r,f,e)
    def inspect(f,e,r):
        out=parent.inspect(f,e,r);matched=binding(f,e,r)
        if not matched:return out
        return dict(out,unbound=[x for x in out['unbound'] if not (x['retail_action'] in matched and
                    x['evidence'].get('reason')=='different page')],unmatched_model_actions=[a for a in out['unmatched_model_actions'] if a not in matched],
                    original_second_bottle=matched)
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,inspect=inspect))
