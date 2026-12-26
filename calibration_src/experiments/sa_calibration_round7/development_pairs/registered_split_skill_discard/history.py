"""Carry verified body intents and clear lingering poison once the corresponding enemy turn has finished."""
from dataclasses import dataclass,fields,replace
from experiments.reward_ui_adapter.model_env import ModelFrame
from ..registered_split_discard import session as physical
from ..registered_three_shapes.position import read
from ...bonfire_offerings import Session
from ...double_split.session import ORDER

life=physical.life
MEDIUM={*life.core.MEDIUM}
PARENTS={*life.core.LARGE,life.core.HOUSE.PARENT}
EXTRA_AT=3323

@dataclass(frozen=True)
class Recorded(ModelFrame):
    retired_source:object=None
    retired_receipts:tuple=()
    def __getattr__(self,key):
        if key.startswith('_') or key in ('retired_source','retired_receipts'):raise AttributeError(key)
        return getattr(self.retired_source,key)

def replay_receipts(frame,receipts):
    values=list(frame.state.vector);indexed=coordinates(values)
    if not indexed or len({r[0] for r in receipts})!=len(receipts):raise ValueError('Invalid slime retirement layout')
    for key,slot,intent,death_turn in receipts:
        size=indexed.get(key)
        if not size or size[0]!=slot:raise ValueError('Retired slime identity differs')
        row=size[1]
        if row[1]!=0 or tuple(row[3:7])!=(0,1,0,0):raise ValueError('Receipt points to a live or blocked slime')
        if key[0] not in MEDIUM|PARENTS or not intent[0] or intent[1]<0 or intent[2]<0:raise ValueError('Incorrect retired slime intent')
        at=993+slot*52 if slot<5 else EXTRA_AT+(slot-5)*52
        values[at+7:at+10]=intent
        if death_turn is not None:
            if key[0] not in MEDIUM or not 0<=death_turn<=values[902]:raise ValueError('Missing medium retirement turn')
            if values[902]>death_turn:values[at+life.POISON]=0
    return tuple(values)

def coordinates(vector):
    count=int(vector[1770])
    if count not in (3,5,7):return None
    rows=list(life.ROWS(vector))
    if count==7:rows.extend((vector[EXTRA_AT:EXTRA_AT+52],vector[EXTRA_AT+52:EXTRA_AT+104]))
    rows=rows[:count];seen={};indexed={}
    for k,row in enumerate(rows):
        wire,maximum=int(row[0]),int(row[2])
        if wire not in MEDIUM|PARENTS or maximum<=0:return None
        name=wire,maximum;ordinal=seen.get(name,0);seen[name]=ordinal+1
        indexed[(*name,ordinal)]=(k,row)
    return indexed

class RetiredRows(Session):
    def __init__(self,delegate,engine):
        super().__init__(delegate,engine)
        self.prior=None;self.history={};self.parent_intents={}
    def project(self,frame):
        v=frame.state.vector
        if frame.done or frame.page!='DELEGATED' or v[4:9]!=(1,20,9,1,7):
            self.prior=None;self.history={};self.parent_intents={};return frame
        indexed=coordinates(v)
        if not indexed:
            self.prior=None;self.history={};self.parent_intents={};return frame
        actual=life.boss.battle.r3.ordinary.observer().inspect(self.engine._source._env)
        order=tuple(actual['physical_order'])
        if (actual['steps']!=frame.engine_steps or len(order)!=int(v[1770]) or order not in ((0,-1,2),*life.core.ORDERS,ORDER)
            or actual['has_horn'] or actual['has_specimen']):
            self.prior=None;self.history={};self.parent_intents={};return frame
        before=self.prior;room=tuple(v[3:10]);receipts=[]
        if before and (before[0]!=room or before[1]+1!=frame.engine_steps):
            before=None;self.history={};self.parent_intents={}
        if before:
            _,_,oldturn,old,oldorder,stream=before
            if oldorder==(0,-1,2) and order in life.core.ORDERS and v[902]==oldturn+1:
                side=life.core.ORDERS.index(order);wire=life.core.LARGE[side]
                for key,(_,current) in indexed.items():
                    if key[0]!=wire or key not in old:continue
                    prev=old[key][1]
                    if prev[6] and not current[6] and current[1]==0:
                        witness=life.retirement(side,prev,stream)
                        if tuple(current[7:10])==tuple(witness[7:10]):self.parent_intents[key]=tuple(witness[7:10])
            for key,(slot,current) in indexed.items():
                if current[1] or current[6] or current[4:7]!=(1,0,0):continue
                if key in self.parent_intents:receipts.append((key,slot,self.parent_intents[key],None))
                if key[0] not in MEDIUM or key not in old:continue
                prior=old[key][1]
                if prior[6] and prior[1]>0:
                    if (prior[7] and not any(n for k,n in enumerate(current[10:],10) if k!=life.POISON)):
                        self.history[key]=(tuple(prior[7:10]),oldturn)
                data=self.history.get(key)
                if data:
                    intent,death_turn=data
                    receipts.append((key,slot,intent,death_turn))
        vector=replay_receipts(frame,receipts) if receipts else v;self.prior=room,frame.engine_steps,v[902],coordinates(vector),order,read(self.engine)['ai']
        if vector==v:return frame
        values={field.name:getattr(frame,field.name) for field in fields(ModelFrame)}
        values['state']=replace(frame.state,vector=vector)
        return Recorded(**values,retired_source=frame,retired_receipts=tuple(receipts))
