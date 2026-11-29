"""Refund the defeated Act II thief's own purse alongside the one-card Crown/Bowl choice."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...death_family.thief_rewards.session import one_escaped
from ...development_rewards.encounters import session as room
from ..registered_looter_bowl import session as previous
from ..registered_bowl_following.session import BREW

STONE=previous.GAME.relic_id('PHILOSOPHERS_STONE')
PARTY={previous.CROWN,previous.BOWL,STONE}


def inventory(base):
    return (base[4:6]==(2,20) and int(base[23])==3 and set(dict(previous.GAME.relics(base)))==PARTY and
            base[16]==2 and all(x in (0,BREW) for x in base[17:19]) and sum(bool(x) for x in base[17:19])<=1)


owed=bind(room.owed,held=inventory)


def physical(provider,packet):
    current=provider.backend._current;b=packet.base
    require(inventory(b) and b[6:10]==(2,0,5,0) and not packet.event and
            current.engine_steps==packet.step_count and current.raw_base==b and len(current.packet_sha256)==64 and
            current.packet_sha256==current.choice_metadata['packet_sha256'],'Stale or unexpected Act II reward')
    result=[];names={1:'CARD',4:'GOLD',6:'SKIP',14:'SINGING_BOWL'}
    for i,choice in enumerate(current.choice_metadata['choices']):
        offset=322+6*i;row=b[offset:offset+6];ref=choice['source_ref'];kind=int(row[0])
        require(kind in names and choice['described'] and choice['kind_name']==names[kind] and choice['kind']==kind
                and choice['slot']==ref['public_slot']==i and choice['sim_action']==81+i and ref['base_offset']==offset
                and ref['container']=='displayed_reward_actions' and choice['parameters']==row[1:5] and row[3:5]==(0,0)
                and row[5]==choice['legal']==packet.mask146[81+i]==1,'Different physical row')
        if kind==1:
            cid=int(row[1]);id_=choice['card_identity']
            require(1<=cid<=len(provider.backend._backend.CARD_IDS) and id_['observation_id']==cid and id_['enum_id']==cid-1 and
                    id_['native_id']==provider.backend._backend.CARD_IDS[cid-1] and row[2] in (0,1),'Wrong reward card identity')
        else:
            require(row[2]==0 and (row[1]>0 if kind==4 else row[1]==0),'Unexpected row payload')
        result.append(row)
    kinds=[r[0] for r in result];ng=kinds.count(4);nc=kinds.count(1)
    require(ng<=2 and nc<=1 and kinds==[4]*ng+[1]*nc+[6]+[14]*nc and
            not any(b[322+len(result)*6:706]) and not any(packet.mask146[81+len(result):]),'Unexpected Crown/Bowl bundles')
    return result


class TwoPurses(room.prev.LooterLoot):
    def __init__(self,provider,core,amount):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read()
        require([r[0] for r in self.rows]==[4,4,1,6,14] and self.rows[0][1]==amount>0 and 10<=self.rows[1][1]<=20,
                'Returned purse cannot be bound to a defeated thief')
        self.amounts=room.AMOUNTS(provider,amount,self.rows[1][1])
        self.bundle,self.memory,self.active=None,set(),True
        self._publish()

    def _read(self):
        return physical(self.provider,self.p)


def install(engine):
    if getattr(engine,'_matched_second_act_thief_bowl',False):return engine
    owner=engine._inner.delegate;capture=owner._capture
    def wrap(source):
        before,balances=owner._prior,getattr(owner,'_pickup_purses',None)
        frame=capture(source)
        if frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or not inventory(source.state.vector):return frame
        env=owner._provider.backend._env
        witness=room.prev.money.combat.r3.ordinary.observer().inspect(env)
        if not one_escaped(witness,source.engine_steps):return frame
        amount=owed(before,source,balances,env)
        if not amount:return frame
        try:reward=TwoPurses(owner._provider,owner._delegate,amount)
        except Unsupported:return frame
        owner._reward=reward
        return capture(source)
    owner._capture=wrap;engine._matched_second_act_thief_bowl=True
    return engine


project=bind(previous.project,Purses=TwoPurses)
