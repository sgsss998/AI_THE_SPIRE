"""Require the same card occurrence and a fully bracketed reward overview before the next Proceed."""
from datetime import datetime
from .preinput_intent import NATIVE_SESSION,BRIDGE_SESSION
from .replay import PILOT,read,target


def stamped_ms(s):
    return datetime.fromisoformat(s).timestamp()*1000


def appended(original,settled,card,native):
    field='master_deck' if native else 'deck'
    upgrade='times_upgraded' if native else 'upgrades'
    total=settled[field]
    if total[:-1]!=original[field] or not total:return False
    keys=['id',upgrade,'uuid']
    if any(total[-1].get(k)!=card.get(k) for k in keys) or not card.get('uuid'):return False
    if any(c.get('uuid')==card['uuid'] for c in original[field]):return False
    return {k:v for k,v in original.items() if k!=field}=={k:v for k,v in settled.items() if k!=field}


class RewardArrival:
    def __init__(self,clocks):
        self.clocks=clocks

    def match(self,point,before_pick,command,settled,proceed):
        if (proceed!='proceed' or before_pick.game['screen_type']!='CARD_REWARD' or
                point is settled or point.game['screen_type']!=settled.game['screen_type'] or
                point.game['screen_type']!='COMBAT_REWARD' or
                not all(p.snapshot['session']==BRIDGE_SESSION for p in (point,before_pick,settled)) or
                settled.snapshot['sequence']!=point.snapshot['sequence']+1):
            return None
        action=target(before_pick,command)
        if action['verb']!='choose' or not all(p.payload['stable_decision'] and
            p.payload['decision_boundary']['admissible'] and p.snapshot['raw']['ready_for_command']
            for p in (before_pick,point,settled)):return None
        idx=action['slot']
        card=before_pick.payload['public_ui']['fields']['offered_cards'][idx]
        bridge_card=before_pick.game['screen_state']['cards'][idx]
        if not (appended(point.payload,settled.payload,card,True)
                and appended(point.game,settled.game,bridge_card,False)
                and card['id']==bridge_card['id'] and card['uuid']==bridge_card['uuid']
                and card['times_upgraded']==bridge_card['upgrades']):return None
        extras=lambda p:{k:v for k,v in p.snapshot['raw'].items() if k not in ('game_state','capture_alignment')}
        if extras(point)!=extras(settled):return None
        proof=self.link(point,before_pick,command,settled,proceed)
        if proof is not None:
            proof.update(accepted_card=card['id'],upgrades=card['times_upgraded'],uuid=card['uuid'])
        return proof

    def link(self,point,before_pick,command,settled,proceed):
        """Certify the unconsumed input's exact capture, allowing one bound read-only state query."""
        if (not all(p.snapshot['session']==BRIDGE_SESSION and p.capture_id in self.clocks.records
                    and p.payload['stable_decision'] and p.payload['decision_boundary']['admissible']
                    and p.snapshot['raw']['ready_for_command'] for p in (before_pick,point,settled)) or
                settled.snapshot['sequence']!=point.snapshot['sequence']+1):
            return None
        requests=[]
        for a,b,cmd,i in ((before_pick,point,command,point.index),(settled,None,proceed,point.index+1)):
            receipt=read(PILOT/f'attempt_{i:04d}.json')
            if receipt['before']!=a.snapshot or (b and receipt['after']!=b.snapshot) or receipt['command']!=cmd:
                return None
            group=[r for r in self.clocks.events if r.get('request_id')==receipt['request_id']]
            selected=[]
            for name in ('request_received','dispatch_intent','dispatched'):
                matches=[r for r in group if r['event']==name]
                if len(matches)!=1:return None
                selected.append(matches[0])
            req,ds,sent=selected
            if (req['request']['expected_raw_hash']!=a.snapshot['raw_hash'] or
                    req['request']['expected_session']!=BRIDGE_SESSION or ds['before']!=a.snapshot
                    or req['request']['command']!=ds['command'] or ds['command']!=sent['command'] or sent['command']!=cmd
                    or not req['event_sequence']<ds['event_sequence']<sent['event_sequence']):return None
            requests.append(selected)
        points=[self.clocks.native[self.clocks.records[p.capture_id]] for p in (before_pick,point,settled)]
        prev,middle,newer=points
        if (not all(r['session']==NATIVE_SESSION and r['kind']=='native_capture' for r in points) or
                not prev['seq']<middle['seq']<newer['seq']):return None
        picked=requests[0][1];later=requests[1][0]
        if not (prev['monotonic_ns']<picked['monotonic']*1e9<middle['monotonic_ns']<
                newer['monotonic_ns']<later['monotonic']*1e9 and
                prev['unix_ms']<=stamped_ms(picked['timestamp_utc'])<=middle['unix_ms']<=
                newer['unix_ms']<stamped_ms(later['request']['created_utc'])):return None
        between=[r for r in self.clocks.events if r['event'] in ('request_received','dispatch_intent','dispatched')
                 and middle['monotonic_ns']<r['monotonic']*1e9<later['monotonic']*1e9]
        query_id=None
        if between:
            if [r['event'] for r in between]!=['request_received','dispatch_intent','dispatched']:return None
            req,q,sent=between
            query_id=req['request_id']
            if (q['request_id']!=sent['request_id'] or q['request_id']!=query_id
                    or req['request']['kind']!=q['kind'] or q['kind']!='query'
                    or q['command']!=sent['command'] or q['command']!='state' or q['action_id'] is not None
                    or q['before']!=point.snapshot or req['request']['expected_decision_hash']!=point.snapshot['decision_hash']
                    or req['request']['expected_session']!=BRIDGE_SESSION
                    or not sent['monotonic']*1e9<newer['monotonic_ns']):return None
            result=[r for r in self.clocks.events if r['event']=='attempt_result' and r.get('request_id')==query_id
                    and r.get('status')=='query_observation']
            if len(result)!=1 or result[0]['before']!=point.snapshot or result[0]['after']!=settled.snapshot:return None
        return dict(original=point.capture_id,settled=settled.capture_id,observation_query_id=query_id,
                    archived_bridge_sequences=[p.snapshot['sequence'] for p in (before_pick,point,settled)],
                    native_record_sequences=[r['seq'] for r in points],
                    picker=command,pick_request_id=picked['request_id'],next_request_id=later['request_id'],
                    next_request_monotonic_ns=round(later['monotonic']*1e9),settled_monotonic_ns=newer['monotonic_ns'])
