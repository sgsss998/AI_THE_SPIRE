"""Supplement the original keyboard menu with waits backed by an identified dying body and discarded Strike."""
from types import SimpleNamespace
from . import timers
NAMES={timers.LOUSE:('FuzzyLouseDefensive','FuzzyLouseNormal'),timers.GREMLINS:('GremlinWarrior','GremlinThief','GremlinThief','GremlinFat')}
def remember(f,e,row):
    a=row.get('aid');snap=row.get('after')
    if type(a) is not int or not 10<=a<60 or not snap:return
    k,slot=divmod(a-10,10)
    if row.get('command')!=f'play {slot+1} {k}':return
    source=timers.source(e,f,a)
    if source is None:return
    g=row['before']['raw']['game_state'];after=snap['raw']['game_state']
    left=g.get('combat_state') or {};right=after.get('combat_state') or {}
    cards=left.get('hand') or []
    if (g['screen_type']!='NONE' or after['screen_type']!='NONE' or
            g['floor']!=after['floor'] or left.get('turn')!=right.get('turn') or slot>=len(cards)):return
    c=cards[slot];hand=[x['uuid'] for x in cards];old=tuple(x['uuid'] for x in left['discard_pile'])
    added=tuple(x['uuid'] for x in right['discard_pile'])
    if (c['id']!='Strike_G' or added!=old+(c['uuid'],) or len(set(added))!=len(added) or
            [z['uuid'] for z in right['hand']]!=hand[:slot]+hand[slot+1:]):return
    e._observed_strike_clock=(f.engine_steps+1,k,source[3][1],added)

def event(f,e,row):
    mark=getattr(f,'strike_clock',None)
    if not mark or mark.phase not in ('flight','landed','after_card') or not f.supported_actions[223] or not timers.complete(f):return
    raw=row['before']['raw'];g=raw['game_state'];c=g.get('combat_state') or {};v=f.state.vector
    if (g['screen_type']!='NONE' or 'wait' not in raw['available_commands'] or
            tuple(g[k] for k in ('current_hp','max_hp','gold','floor','act'))!=v[:5] or
            c.get('turn')!=int(v[902])+1 or c.get('player',{}).get('energy')!=v[901]):return
    actors=timers.actors(v);original=c.get('monsters',[])
    if tuple(m['id'] for m in original)!=NAMES.get(timers.species(actors)):return
    for m,r in zip(original,actors,strict=True):
        if (m['current_hp'],m['max_hp'],m['block'],not m['is_gone'])!=(r[1],r[2],r[3],bool(r[6])) or m.get('half_dead'):return
    body=original[mark.slot];power='Poison' if mark.field==timers.POISON else 'Weakened'
    if {p['id']:p['amount'] for p in body['powers']}!={power:mark.stacks}:return
    native=c.get('discard_pile') or [];_,pile=timers.piles.objects(e._source._env)
    if (not native or not pile or [e._source._backend.CARD_IDS[r[0]-1] for r in pile]!=[x['id'] for x in native]):return
    proof=getattr(e,'_observed_strike_clock',None)
    if not proof or proof[:3]!=(f.engine_steps-int(mark.phase=='after_card'),mark.slot,mark.card):return
    names=tuple(c['uuid'] for c in native);original=proof[3];i=len(original)-1
    if not original or names[:len(original)]!=original or pile[i][1]!=mark.card or native[i]['id']!='Strike_G':return
    return dict(operation='discard_landing' if mark.phase=='flight' else 'corpse_fade',card_uuid=native[i]['uuid'],
                model_instance=mark.card,actor=body['id'],slot=mark.slot,stacks=mark.stacks,power=power)

def controls(parent):
    def inspect(f,e,row):
        out=parent.inspect(f,e,row);evidence=event(f,e,row)
        if evidence is None:return out
        return dict(out,unmatched_model_actions=[a for a in out['unmatched_model_actions'] if a!=223],original_wait=evidence)
    def reverse(a,row,f,e):
        if a==223 and (evidence:=event(f,e,row)):
            return 'wait 20' if evidence['operation']=='discard_landing' else 'wait 120'
        return parent.model_to_original(a,row,f,e)
    def forward(row,f,e):
        remember(f,e,row)
        if row['aid']==223 and (evidence:=event(f,e,row)):
            command='wait 20' if evidence['operation']=='discard_landing' else 'wait 120'
            if row['command']==command:return 223,evidence
        return parent.original_action(row,f,e)
    from . import elapsed
    wall=SimpleNamespace(**dict(vars(parent.wall),retail_replay=elapsed.wrap(parent.wall.retail_replay))) if hasattr(parent,'wall') else None
    extras=dict(wall=wall) if wall is not None else {}
    return SimpleNamespace(**dict(vars(parent),original_action=forward,inspect=inspect,model_to_original=reverse,**extras))
