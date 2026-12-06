"""Keep the original Curl Up visible until its queued block is settled."""
from dataclasses import replace
from .readers import pending
from ..registered_enemy_exits import session as insects
from ..following_combat.session import CARDS,decision_pages

DAGGER=CARDS['DAGGER_THROW']+1
ROWS=insects.battle.r3.ordinary.rows
CURL=insects.CURL

def install_engine(engine):
    return engine

def discard(raw):
    if not raw.hand_order.active:return False
    selection=raw.choice_metadata['selection']
    return selection['task_name']=='DISCARD' and selection['pick_count']==1 and not selection['can_pick_zero']

def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing
    previous=None;queued=None
    def publish(f):
        nonlocal previous,queued
        old,previous=previous,None
        before=pages._source;out=parent(f);raw=back._raw
        if f.done or f.page!='DELEGATED' or f.state.vector[5:8]!=(20,9,1) or raw is not back._source._current:
            queued=None;return out
        rows=ROWS(raw.raw_base);env=back._source._env
        if discard(raw):
            action=getattr(pages,'_last_action',None)
            if old and before is old[0] and f.engine_steps==before.engine_steps+1 and action in old[1]:
                slot,prior=old[1][action];now=rows[slot]
                if now[0]==prior[0] and now[2]==prior[2] and 0<now[1]<prior[1] and now[6] and not now[CURL]:
                    queued=slot,now[:4],prior[CURL],tuple(raw.raw_base[3:10])
            if queued:
                slot,body,curl,room=queued
                if (tuple(raw.raw_base[3:10])==room and rows[slot][:4]==body and not rows[slot][CURL]
                        and pending().pending_block(env,slot,int(curl))):
                    vector=list(out.state.vector);at=993+52*slot
                    if tuple(vector[at:at+4])==tuple(body) and not vector[at+CURL]:
                        vector[at+CURL]=curl
                        out=pages._current=replace(out,state=replace(out.state,vector=tuple(vector)))
                else:queued=None
            return out
        queued=None
        targets={}
        for binding in raw.bindings:
            a=binding.policy_id
            if not (10<=a<60 and binding.operation=='fixed' and f.supported_actions[a] and raw.backend_mask[binding.simulator_id]):continue
            slot,card=divmod(a,10);slot-=1
            if raw.raw_base[1253+6*card]!=DAGGER:continue
            row=rows[slot]
            if row[0] in insects.LOUSE and row[6] and row[CURL]>0:
                targets[a]=(slot,row)
        if targets:previous=(f,targets)
        return out
    pages._publish=publish
    return owner
