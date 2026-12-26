"""One original-game keyboard input, after binding it to this isolated PID and a proven HAND choice."""
import json
import subprocess
import sys
import time
from .staging import CASES,HERE,PROJECT
from native_pilot import libraries,bind,read,append
from native_runtime import write
from silent_env.native_compare import load_native_capture

def actual(dest,t,session,log,frame):
    tag=frame.raw['capture_alignment']
    scope=dict(native_session=tag['native_session'],bridge_session=frame.session,bridge_sequence=frame.sequence,
               native_after_sequence=0,native_through_sequence=tag['native_record_sequence'])
    proof=load_native_capture(log,tag['capture_id'],bridge_log=session/'raw.jsonl',scope=scope)
    assert proof.evidence['bracket_verified'] and proof.evidence['exact_capture_binding']
    assert proof.evidence['bridge_raw_sha256']==frame.raw_hash
    return proof.payload

def apply(mode,kind):
    dest=PROJECT/'native_runtime'/CASES[kind][0]
    typ,*_=libraries(dest);t,session,log,_=bind(dest,typ)
    b=t.read_current();n=actual(dest,t,session,log,b)
    g=b.raw['game_state'];s=g['screen_state'];audit=dest/'reward_audit'
    assert g['seed']==CASES[kind][3] and g['floor']==1 and g['screen_type']=='HAND_SELECT'
    assert n['independent_legal_actions']['status']=='complete'
    options=n['independent_legal_actions']['semantic_actions']
    assigned=read(dest/'game/preferences/STSInputSettings')
    if mode=='choose':
        assert not s['selected'] and len(s['hand'])==3 and s['hand'][0]['id']=='Defend_G'
        uid=s['hand'][0]['uuid'];assert options[0]['object_uuid']==uid and options[0]['choice_index']==0
        assert assigned['CARD_1']=='8' # GDX Keys.NUM_1, macOS virtual key 18.
        code=18;action='native_card_1'
    else:
        uid=read(audit/'gui_choose_after.json')['chosen_uuid']
        assert [c['uuid'] for c in s['selected']]==[uid] and any(a['type']=='confirm' for a in options)
        assert assigned['CONFIRM']=='66' # GDX Keys.ENTER, macOS virtual key 36.
        code=36;action='native_confirm'
    pid=read(dest/'process.json')['pid']
    assert read(session/'session.json')['parent_pid']==pid and not (dest/'process_exit.json').exists()
    receipt=audit/f'gui_{mode}_dispatch.json';assert not receipt.exists()
    write(receipt,dict(pid=pid,before=b.as_dict(),chosen_uuid=uid,action=action,mac_key=code,native_legal=options))
    subprocess.run(['/usr/bin/swift',str(HERE/'key.swift'),str(pid),str(code)],check=True)
    until=time.monotonic()+3
    while time.monotonic()<until and t.read_current().sequence==b.sequence:time.sleep(.03)
    now=t.read_current()
    if now.sequence==b.sequence:
        q=t.query_state(timeout=8);write(audit/f'gui_{mode}_query.json',q.as_dict());now=t.read_current()
    post=now.raw['game_state']
    if mode=='choose':assert [c['uuid'] for c in post['screen_state']['selected']]==[uid]
    else:assert post['screen_type']=='NONE' and uid in [c['uuid'] for c in post['combat_state']['discard_pile']]
    write(audit/f'gui_{mode}_after.json',dict(snapshot=now.as_dict(),chosen_uuid=uid,physical_input=action,
        bridge_policy_request=False,native_capture=now.raw['capture_alignment']['capture_id']))

if __name__=='__main__':apply(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else 'whetstone')
