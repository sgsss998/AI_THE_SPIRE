"""Keep the returned stolen money distinct from the ordinary reward alongside Singing Bowl."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards.encounters import session as room
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...advanced_choices.rewards import vouchers

GAME=room.game
RING,BOWL,CROWN,COURIER=(GAME.relic_id(k) for k in ('RING_OF_THE_SNAKE','SINGING_BOWL','BUSTED_CROWN','THE_COURIER'))
HELD=({BOWL,CROWN},{RING,BOWL},{RING,BOWL,COURIER})
POT={28,42}
def eligible(v):
    held=GAME.relics(v)
    return len(set(k for k,n in held))==len(held) and set(k for k,n in held) in HELD and v[16]==2
earned=bind(room.owed,held=eligible)

def verified_rows(provider,p):
    raw=provider.backend._current;b=p.base
    require(raw.engine_steps==p.step_count and raw.raw_base==b and raw.packet_sha256==raw.choice_metadata['packet_sha256']
            and b[4:10]==(1,20,2,0,5,0) and eligible(b),'Stale or unrelated Looter packet')
    rows=[]
    for j,c in enumerate(raw.choice_metadata['choices']):
        k=322+6*j;r=b[k:k+6];ref=c['source_ref']
        require(c['described'] and c['slot']==ref['public_slot']==j and ref['base_offset']==k and ref['container']=='displayed_reward_actions'
                and c['sim_action']==81+j and c['kind']==r[0] and c['parameters']==r[1:5]
                and c['kind_name']=={1:'CARD',3:'POTION',4:'GOLD',6:'SKIP',14:'SINGING_BOWL'}.get(r[0])
                and r[3:5]==(0,0) and c['legal']==p.mask146[81+j]==r[5] and (r[0]==3 or r[5]),
                'Unverified physical reward occurrence')
        if r[0]==1:
            d=c['card_identity'];require(d['observation_id']==r[1] and d['enum_id']==r[1]-1
                    and d['native_id']==provider.backend._backend.CARD_IDS[int(r[1])-1] and r[2] in (0,1),'Wrong card instance')
        else:require(r[2]==0 and (r[0]!=3 or r[1] in POT),'Unknown potion or reward parameters')
        rows.append(r)
    kinds=[r[0] for r in rows]
    width=1 if CROWN in dict(GAME.relics(b)) else 3
    require(kinds.count(4)<=2 and kinds.count(1) in (0,width) and kinds.count(3)<=1 and
            kinds==[4]*kinds.count(4)+[1]*kinds.count(1)+[3]*kinds.count(3)+[6]+[14]*bool(kinds.count(1))
            and not any(b[322+6*len(rows):706]) and not any(p.mask146[81+len(rows):]),'Wrong Looter reward layout')
    return rows

class Purses(room.prev.LooterLoot):
    def __init__(self,provider,core,amount):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read()
        require(self.rows[0][:2]==(4,amount) and amount>0 and self.rows[1][0]==4 and 10<=self.rows[1][1]<=20
                and not any(self.p.base[17:22]) and self.rows[-1][0]==14,'Expected returned gold, ordinary gold and Bowl')
        self.amounts=room.AMOUNTS(provider,amount,self.rows[1][1])
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()
    def _read(self):return verified_rows(self.provider,self.p)

def install(e):
    if getattr(e,'_confirmed_looter_bowl',False):return e
    owner=e._inner.delegate;old=owner._capture
    def capture(source):
        before=owner._prior;observed=getattr(owner,'_pickup_purses',None)
        f=old(source)
        if not before or f.page!='REWARD_UNVERIFIED' or owner._reward is not None:return f
        v=source.state.vector
        if v[3]<=0 or v[4:10]!=(1,20,2,0,5,0) or not eligible(v):return f
        env=owner._provider.backend._env
        actors=room.enemy_receipt(env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='LOOTER' or actors[0]['escaping']:return f
        amount=earned(before,source,observed,env)
        if not amount:return f
        try:reward=Purses(owner._provider,owner._delegate,amount)
        except Unsupported:return f
        owner._reward=reward
        return old(source)
    owner._capture=capture;e._confirmed_looter_bowl=True
    return e

def project(f,e):
    owner=e._inner.delegate._reward
    if (type(owner) is not Purses or f.page not in ('COMBAT_REWARD','CARD_REWARD')
            or not f.action_gaps or set(f.action_gaps)-GAPS or owner.frame().policy.unknown_actions):return f
    v=f.state.vector;actual=vouchers(f,owner)
    show=[v[k:k+6] for k in range(322,706,6) if v[k] and not v[k+4]]
    options={110+j for j in range(len(show))}|{177 if f.page=='CARD_REWARD' else 171}
    potions={105+j for j,n in enumerate(v[17:19]) if n}
    if (show!=actual or options|potions!=set(owner._actions) or set(owner._actions)!={a for a,on in enumerate(f.supported_actions) if on}):
        return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
