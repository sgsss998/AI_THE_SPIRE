"""Physical Calling Bell gifts, including their pickup counters and Pear's health increase."""
from experiments.reward_ui_adapter.adapter import Exit,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...deep_state.historical_routes.current.bell import session as old

game=old.gifts.event
# Public counters encode original -1 as 0, original 0 as 1.
COUNTER={game.relic_id(name):value for name,value in {
    'NUNCHAKU':1,'PEAR':0,'DEAD_BRANCH':0,'TINY_CHEST':1,
    'SINGING_BOWL':0,'INCENSE_BURNER':1,'THE_BOOT':0,'TURNIP':0}.items()}
PEAR=game.relic_id('PEAR')
BLOOM=game.relic_id('MARK_OF_THE_BLOOM')
shelf=_local_dependencies(old.shelf,PASSIVE=set(COUNTER))

def expected(v,rows,index,w):
    require(tuple(w[12:15])==tuple(v[12:15]) and game.deck(w)==game.deck(v),'Bell altered a key or permanent card')
    if rows[index][0]==6:
        hp=v[0]+int((v[1]-v[0])*.75+.5)
        require(tuple(w[:10])==(hp,v[1],v[2],v[3],v[4]+1,20,5,0,8,0) and tuple(w[16:24])==tuple(v[16:24]) and game.relics(w)==game.relics(v),'Boss exit differs in act, health or inventory')
        return
    item=rows[index][1]
    require(item in COUNTER and item not in dict(game.relics(v)) and v[23]<40,'Missing or ambiguous Bell pickup')
    want=list(v[:112])
    if item==PEAR:want[0]+=10;want[1]+=10
    offset=32+2*int(v[23]);want[23]+=1;want[offset:offset+2]=[item,COUNTER[item]]
    remain=rows[:index]+rows[index+1:]
    actual=tuple(tuple(w[start:start+6]) for start in range(322,322+6*len(remain),6))
    require(list(w[:112])==want and actual==remain and not any(w[322+6*len(remain):706]),'Wrong gift instance, counter, health or remaining offers')

class Reward(old.Bell):
    initialize=_local_dependencies(old.Bell.__init__,shelf=shelf)
    def __init__(self,provider,source):
        self.warned=False;self.tip=False
        self.initialize(provider,source)
        v=self.packet.base
        require(not any(v[17:22]) and BLOOM not in dict(game.relics(v)),'Unverified Bell belt or healing')
        for i in range(len(self.rows)):
            trial=provider.backend._env.clone();trial.step(81+i)
            expected(v,self.rows,i,trial.observe())

    def publish(self):
        from dataclasses import replace
        super().publish()
        if self.preview:return
        policy=self.view.policy;v=list(policy.base1761)
        if self.tip:
            self._actions={172:('dismiss',None)}
            policy=replace(policy,page='BOSS_BELL_LEAVE_WARNING',mask189=tuple(i==172 for i in range(189)))
        elif len(self.rows)==4 and not self.warned:
            self._actions[171]=('warn',None)
        else:
            # After the warning, the native proceed button now leaves immediately.
            j=322+6*(len(self.rows)-1);v[j:j+6]=self.rows[-1]
        self.view=replace(self.view,policy=replace(policy,base1761=tuple(v)))

    def step(self,action,*,token):
        require(self.active and self.token==token and self.provider.peek()==self.packet and action in self._actions,'Stale or unavailable Bell action')
        op,raw=self._actions[action]
        if op=='dismiss':
            self.tip=False;self.publish();return self.frame()
        if op=='warn':
            self.warned=True;self.tip=True;self.publish();return self.frame()
        if op=='confirm':
            self.preview=False;self.publish();return self.frame()
        require(op in ('take','leave'),'Unsupported Bell operation')
        index=raw-81;before=self.packet
        branch=self.provider.backend._env.clone();branch.step(raw)
        expected(before.base,self.rows,index,branch.observe())
        following=self.provider.step(raw);self.active=False
        require(following.step_count==before.step_count+1,'Gift consumption did not commit exactly once')
        expected(before.base,self.rows,index,following.base)
        if op=='leave':return Exit()
        rest=shelf(self.provider,following)
        require(rest==self.rows[:index]+self.rows[index+1:],'Reward shelf changed after committing')
        self.packet=following;self.rows=rest;self.active=True;self.publish();return self.frame()

install=_local_dependencies(old.install,Bell=Reward)
_project=_local_dependencies(old.project,Bell=Reward)

def project(f,engine):
    from dataclasses import replace
    f=_project(f,engine)
    owner=engine._inner.delegate._reward
    if f.page!='BOSS_BELL_LEAVE_WARNING' or not isinstance(owner,Reward) or not owner.tip:return f
    # Mark a public confirmation after the core has processed its unchanged reward screen.
    v=list(f.state.vector);v[6]=4
    return replace(f,state=replace(f.state,vector=tuple(v)))
