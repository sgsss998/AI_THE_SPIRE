"""Optional historical comparison only. Authenticate a passive one-field update before native input."""
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from hashlib import sha256
import json
from .replay import PILOT,check,read

NATIVE_SESSION='native_1794933778305_1012289669187208'
BRIDGE_SESSION='674233a1-7f73-49fe-9126-6fc2fd182fd7'
NATIVE_HASH='d33de2fcd204732d1c1030c6a8efb81c5867eb55b2f71f40f3e3e09a86287673'
BRIDGE_HASH='673fe34d368c22eef1f78045d8b59a7cf93eb979bd7245043b69956e741e7a52'


def file_rows(path,digest):
    data=path.read_bytes()
    check(sha256(data).hexdigest()==digest,'Unexpected episode log hash')
    return [json.loads(row) for row in data.splitlines()]


def digest_payload(payload):
    return sha256(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def changed_intent(before,after,scope="single_field"):
    if scope not in ("single_field","intent_display"):raise ValueError('Unknown alignment scope')
    def visible(p):
        return (p['stable_combat'] and p['stable_decision'] and p['decision_boundary']['admissible']
                and all(r['id']!='Runic Dome' for r in p['relics']))
    if not visible(before) or not visible(after) or len(before['monsters'])!=len(after['monsters']):
        return None
    reconstructed=deepcopy(before)
    diffs=[]
    for i,(a,b) in enumerate(zip(before['monsters'],after['monsters'])):
        if a.get('intent')==b.get('intent'):continue
        if (a.get('intent_visible') is not True or b.get('intent_visible') is not True
                or a.get('intent')!='DEBUG' or b.get('intent') in (None,'NONE','DEBUG','UNKNOWN')):
            return None
        if any(a.get(k) is not False or b.get(k) is not False for k in
               ('escaped','half_dead','is_dead','is_dying','is_escaping')) or a.get('hp',0)<=0:
            return None
        names=['intent']
        if scope=="intent_display" and b['intent'].startswith('ATTACK'):
            if (type(b.get('intent_display_damage')) is not int or b['intent_display_damage']<0
                    or type(b.get('intent_is_multi')) is not bool or
                    b['intent_is_multi'] and (type(b.get('intent_display_hits')) is not int or b['intent_display_hits']<=0)):
                return None
            names+=['intent_display_damage','intent_display_hits']
        for key in names:reconstructed['monsters'][i][key]=b[key]
        diffs.append((i,a['intent'],b['intent'],[key for key in names if a[key]!=b[key]]))
    if len(diffs)!=1 or reconstructed!=after:return None
    return diffs[0]


class PreinputIntent:
    def __init__(self,scope='single_field'):
        if scope not in ('single_field','intent_display'):raise ValueError('Unknown alignment scope')
        self.scope=scope
        runtime=PILOT.parent
        self.native=file_rows(runtime/'native_oracle'/NATIVE_SESSION/'native_oracle.jsonl',NATIVE_HASH)
        self.events=file_rows(runtime/'bridge/sessions'/BRIDGE_SESSION/'attempts.jsonl',BRIDGE_HASH)
        for stream,session,order in ((self.native,NATIVE_SESSION,'seq'),(self.events,BRIDGE_SESSION,'event_sequence')):
            check(all(r['session']==session and r[order]==i+1 for i,r in enumerate(stream)),'Broken same-session ordering')
        self.records={r['data']['capture_id']:i for i,r in enumerate(self.native) if r['kind']=='native_capture'}

    def match(self,point,command):
        if (point.capture_id not in self.records or point.snapshot['session']!=BRIDGE_SESSION
                or not point.snapshot['raw']['ready_for_command']):return None
        receipt=read(PILOT/f'attempt_{point.index+1:04d}.json')
        if receipt['before']!=point.snapshot or receipt['command']!=command:return None
        events=[r for r in self.events if r.get('request_id')==receipt['request_id']]
        received,dispatch,sent=([r for r in events if r['event']==s] for s in ('request_received','dispatch_intent','dispatched'))
        check(len(received)==len(dispatch)==len(sent)==1,'Ambiguous action receipt')
        received,dispatch,sent=received[0],dispatch[0],sent[0]
        request=received['request']
        check(request['expected_session']==BRIDGE_SESSION and request['expected_sequence']==point.snapshot['sequence']
              and request['expected_raw_hash']==point.snapshot['raw_hash'] and request['command']==command
              and dispatch['before']==point.snapshot and dispatch['command']==sent['command']==command
              and received['event_sequence']<dispatch['event_sequence']<sent['event_sequence']
              and received['monotonic']<dispatch['monotonic']<sent['monotonic'],'Unbound first input')
        ix=self.records[point.capture_id]
        original=self.native[ix]
        previous=self.native[ix-1]
        record=self.native[ix+1]
        if previous['kind']!='native_state' or record['kind']!='native_state':return None
        for r in (previous,record):
            check(r['data']['payload_sha256']==digest_payload(r['data']['payload']),'Passive payload digest mismatch')
        if previous['data']['payload']!=point.payload:return None
        # Both process clocks must show settlement before even creating/receiving the action request.
        boundary=received['monotonic']*1e9
        create_ms=datetime.fromisoformat(request['created_utc']).timestamp()*1000
        receive_ms=datetime.fromisoformat(received['timestamp_utc']).timestamp()*1000
        dispatch_ms=datetime.fromisoformat(dispatch['timestamp_utc']).timestamp()*1000
        if not (original['monotonic_ns']<record['monotonic_ns']<boundary and
                original['unix_ms']<=record['unix_ms']<create_ms<=receive_ms<=dispatch_ms):
            return None
        if self.native[ix+2]['monotonic_ns']<=boundary:return None
        # Reject any other game's control command between the exact capture and this request.
        if any(e['event'] in ('request_received','dispatch_intent','dispatched') and
               original['monotonic_ns']<e['monotonic']*1e9<boundary for e in self.events):
            return None
        passive=record['data']['payload']
        diff=changed_intent(point.payload,passive,self.scope)
        if diff is None:return None
        i,old,new,keys=diff
        raw=point.game['combat_state']['monsters'][i]
        if raw.get('intent')!=old or raw['id']!=passive['monsters'][i]['id']:return None
        proof=dict(native_session=NATIVE_SESSION,bridge_session=BRIDGE_SESSION,
                   capture_id=point.capture_id,native_exact_record=original['seq'],native_passive_record=record['seq'],
                   record_payload_sha256=record['data']['payload_sha256'],before_request_id=receipt['request_id'],
                   request_record=received['event_sequence'],dispatch_record=dispatch['event_sequence'],
                   capture_monotonic_ns=original['monotonic_ns'],passive_monotonic_ns=record['monotonic_ns'],
                   request_monotonic_ns=round(boundary),dispatch_monotonic_ns=round(dispatch['monotonic']*1e9),
                   passive_unix_ms=record['unix_ms'],request_created_ms=create_ms,
                   field=f'monsters[{i}].intent',exact_value=old,preinput_value=new)
        if self.scope=='intent_display':
            proof['scope']=self.scope
            proof['changed_public_fields']=keys
            monster=passive['monsters'][i]
            proof['settled_public_display']=[new,monster['intent_display_damage'] if new.startswith('ATTACK') else 0,
                (monster['intent_display_hits'] if monster['intent_is_multi'] else 1) if new.startswith('ATTACK') else 0]
        return replace(point,payload=passive),proof
