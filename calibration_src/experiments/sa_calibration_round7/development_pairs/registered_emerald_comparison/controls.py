"""Distinguish an independent green elite key from a blue key linked to a chest relic."""
from types import SimpleNamespace
from ...reward_carry.emerald import Emerald

def binding(game,frame,engine):
    if frame.page!='COMBAT_REWARD' or game['screen_type']!='COMBAT_REWARD':return None
    owner=engine._inner.delegate._reward
    if not isinstance(owner,Emerald) or not owner.active or owner.bundle is not None:return None
    native=[i for i,item in enumerate(game['screen_state']['rewards']) if item['reward_type']=='EMERALD_KEY']
    projected=[(a,j) for a,(op,j) in owner.choices.items() if op=='green']
    if len(native)!=1 or len(projected)!=1:return None
    action,slot=projected[0];source=engine._raw
    v=frame.state.vector
    if not (110<=action<170 and 0<=slot<len(owner.rows) and not v[13] and frame.supported_actions[action]
            and owner.p==owner.provider.peek() and source is engine._source._current
            and source.raw_base==owner.p.base and frame.engine_steps==source.engine_steps==owner.p.step_count
            and source.packet_sha256==source.choice_metadata['packet_sha256']
            and owner._actions.get(action)==('green',81+slot) and owner.p.mask146[81+slot]
            and engine._source._env.is_valid(81+slot)):return None
    item=source.choice_metadata['choices'][slot];key=(5,1,0,0,0,1)
    start=322+6*(action-110)
    if not (tuple(owner.rows[slot])==v[start:start+6]==key and item['kind_name']=='KEY'
            and item['legal'] and item['sim_action']==81+slot and item['source_ref']['public_slot']==slot
            and item['source_ref']['container']=='displayed_reward_actions'):return None
    return native[0],action,slot

def decode(items,action):
    i=action-110
    if not isinstance(items,(tuple,list)) or i>=len(items):return items
    if list(items[i])!=['SAPPHIRE_KEY','invalid']:return items
    updated=list(items);updated[i]=['EMERALD_KEY',None];return updated

def wrap(parent):
    def forward(row,f,e):
        match=binding(row['before']['raw']['game_state'],f,e)
        if match and row['aid']==110+match[0] and row['command']=='choose '+str(match[0]):
            return match[1],dict(reward=['EMERALD_KEY',None],physical_slot=match[2],model=match[1])
        return parent.original_action(row,f,e)
    def reverse(a,row,f,e):
        match=binding(row['before']['raw']['game_state'],f,e)
        if match and a==match[1]:return 'choose '+str(match[0])
        return parent.model_to_original(a,row,f,e)
    def inspect(f,e,row):
        out=parent.inspect(f,e,row)
        match=binding(row['before']['raw']['game_state'],f,e)
        if not match or 110+match[0] not in row['legal']:return out
        failures=[x for x in out['unbound'] if not(x.get('retail_action')==110+match[0]
                  and x.get('evidence',{}).get('reward') in (('EMERALD_KEY',None),['EMERALD_KEY',None]))]
        return dict(out,unbound=failures,unmatched_model_actions=[a for a in out['unmatched_model_actions'] if a!=match[1]])
    def decoded(game,f,e):
        native,model=parent.decoded(game,f,e);match=binding(game,f,e)
        if match and 'rewards' in model:model=dict(model,rewards=decode(model['rewards'],match[1]))
        return native,model
    def comparator(signature):
        base=parent.make_comparator(signature)
        def check(e,f,snap):
            out=dict(base(e,f,snap));match=binding(snap['raw']['game_state'],f,e)
            diff=out.get('rewards')
            if match and isinstance(diff,dict) and 'model' in diff:
                fixed=decode(diff['model'],match[1])
                if fixed==diff['original']:del out['rewards']
                else:out['rewards']=dict(diff,model=fixed)
            return out
        return check
    return SimpleNamespace(**dict(vars(parent),original_action=forward,model_to_original=reverse,
                           inspect=inspect,decoded=decoded,make_comparator=comparator))
