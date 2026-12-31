"""Audit the appended pending potion and autoplay fields independently of the simulator driver."""
import json
from pathlib import Path
from silent_env.observation import schema
SPEC=json.loads(Path(__file__).with_name('schema.json').read_text())
ENUM=schema()['enums']
POTIONS=ENUM['Potion'];EXPLOSIVE=POTIONS['EXPLOSIVE_POTION']+1;CHAOS=POTIONS['DISTILLED_CHAOS']+1
CARD_IDS={v+1 for v in ENUM['CardId'].values()}

def problem(name,want,got):return dict(kind=name,expected=want,actual=got)


def audit_frame(frame,offset=3173):
    v=frame.state.vector;issues=[]
    if len(v)!=offset+150 or len(frame.supported_actions)!=193:return [problem('hand_queue_dimensions',[offset+150,193],[len(v),len(frame.supported_actions)])]
    tail=v[offset:]
    if any(tail) and (frame.done or not v[7]):return [problem('hand_queue_outside_combat','empty',list(tail))]
    for pos,code in enumerate(tail[:50]):
        if not code:continue
        if type(code) is not int or code<0 or (code//6==EXPLOSIVE and code%6!=0) or code//6 not in (EXPLOSIVE,CHAOS):
            issues.append(problem('pending_potion_effect_at_'+str(pos),'tested physical potion and target',code))
    for i in range(10):
        row=tail[50+10*i:60+10*i]
        if not any(row):continue
        cid,instance,special,cost,turn,flags,target,energy,use_flags,regret=row
        if (not all(type(k) is int for k in row) or cid not in CARD_IDS or instance<0 or not -2<=cost<=127
            or not -2<=turn<=127 or not 0<=flags<=7 or not 0<=target<=5 or energy<0 or not 0<=use_flags<=255 or regret<0):
            issues.append(problem('autoplay_card_at_'+str(i),'valid physical queued card',list(row)))
    return issues


def audit_transition(before,action,after,offset=3173):
    if len(before.state.vector)!=offset+150 or len(after.state.vector)!=offset+150:return []
    a,b=before.state.vector,after.state.vector
    if (before.page not in ('DELEGATED','SETUP_HAND') or not a[7] or a[905]!=2 or b[905]!=2 or a[26] not in (6,9,19,21,22,28)
        or not any(a[2684:2694]) or a[26:29]!=b[26:29] or a[1253:1313]!=b[1253:1313]):return []
    if 105<=action<110:
        slot=action-105
        if a[17+slot] and b[17+slot]==0 and a[offset:]!=b[offset:]:
            return [problem('hand_discard_queued_an_effect',list(a[offset:]),list(b[offset:]))]
    if 70<=action<75 and a[17+action-70] in (EXPLOSIVE,CHAOS) and b[17+action-70]==0:
        potion=int(a[17+action-70]);old=a[offset:offset+50];new=b[offset:offset+50]
        additions=[k for i,k in enumerate(new) if k!=old[i]]
        if not additions or any(k//6!=potion for k in additions):return [problem('hand_drink_missing_from_waiting_queue',potion,additions)]
    return []
