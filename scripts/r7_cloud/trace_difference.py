"""Find the first decision at which a local Mac witness and an independent Linux route differ."""
import argparse
import base64
import gzip
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import struct
import sys
import tempfile

import probe_runtime as probe
from linux_fixed704 import MAC, EDITION, document

ROUTES = {
    886: "0cd85bf8decf19219f1ada1e67c9c03d438265ed985edd302f393b2e21dda86b",
    1052: "fb8c74a436a9147c4daf8b7fed91b86582b5f655620216deba13a2a7c4d56576",
    1504: "1ccced38c1359f3056bf157dcbdd14f400bb5a20c8a9cd45381ddb1d860fa002",
    2069: "4c30d3c11a3e461800acc7b61622606c99606c342a862a22a376f99611c4a843",
}

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def record(frame, policy_action, episode):
    raw = episode.state_bytes(frame.state.vector)
    return dict(
        frame=episode.fingerprint(frame).hex(), action=policy_action, page=frame.page,
        state=base64.b64encode(raw).decode(), state_version=frame.state.state_version,
        action_version=frame.action_version, engine_steps=frame.engine_steps, done=frame.done,
        gaps=list(frame.action_gaps), action_width=len(frame.supported_actions),
        supported=[i for i,x in enumerate(frame.supported_actions) if x],
        mask=None if frame.policy_mask is None else [i for i,x in enumerate(frame.policy_mask) if x],
    )

def validate_witness(frame):
    h=hashlib.sha256(base64.b64decode(frame['state'],validate=True))
    for mask in (frame['supported'],frame['mask']):
        if mask is None:
            h.update(b'?')
        else:
            if mask!=sorted(set(mask)) or any(not 0<=i<frame['action_width'] for i in mask):
                raise ValueError('Invalid mask in witness')
            bits=bytearray(frame['action_width'])
            for i in mask:bits[i]=1
            h.update(bits)
    h.update(json.dumps([frame['page'],frame['state_version'],frame['action_version'],frame['done'],
                         frame['engine_steps'],frame['gaps']],separators=(',',':')).encode())
    if h.hexdigest()!=frame['frame']:raise ValueError('Witness frame does not reproduce its fingerprint')


def compare(mac, linux):
    differences={key:[mac[key],linux[key]] for key in mac if key not in ('frame','state') and mac[key]!=linux[key]}
    left,right=(base64.b64decode(row['state'],validate=True) for row in (mac,linux))
    if len(left)!=len(right):
        differences['state_width']=[len(left)//8,len(right)//8]
    else:
        fields=[]
        for k in range(0,len(left),8):
            a,b=left[k:k+8],right[k:k+8]
            if a!=b:
                fields.append(dict(index=k//8,mac=struct.unpack('<d',a)[0],linux=struct.unpack('<d',b)[0],
                                   mac_bits=a.hex(),linux_bits=b.hex()))
        if fields:differences['state_fields']=fields
    if (mac['frame']!=linux['frame'])!=bool(set(differences)-{'action'}):
        raise ValueError("Published fingerprint disagrees with its components")
    return differences

def load_reference(index):
    match,=(probe.REPORTS/'development_pairs'/probe.CANDIDATE/'cohort'/MAC).rglob(f'routes/{index:04}.json.gz')
    data=match.read_bytes()
    if digest(data)!=ROUTES[index]:raise ValueError(f"Archived job {index} changed")
    packed=json.loads(gzip.decompress(data))
    return packed['identity']['job'], packed['row']

def observations(module, job, row):
    from experiments.sa_calibration_round7 import episode
    from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay,step
    engine,session,frame=replay(module,job,[])
    history=hashlib.sha256()
    for action in [*row['actions'],None]:
        decision=record(frame,action,episode)
        history.update(bytes.fromhex(decision['frame']))
        yield decision
        if action is not None:
            if not frame.supported_actions[action]:raise ValueError(f"Observed action is unavailable: {action}")
            frame=step(session,frame,action)
    if history.hexdigest()!=row['trace_sha256']:
        raise ValueError(f"Frame replay does not reproduce the archived policy trace {row['trace_sha256']}: {history.hexdigest()}")

def witness_path(index):
    return Path(__file__).resolve().parent/'difference_inputs'/f'{index:04}.jsonl.gz'

def encode_frames(stream,frames):
    previous=()
    for frame in frames:
        raw=base64.b64decode(frame.pop('state'),validate=True)
        words=struct.unpack('<%dQ'%(len(raw)//8),raw)
        if not previous:previous=(0,)*len(words)
        if len(previous)!=len(words):raise ValueError('State width changed mid-episode')
        frame['state_width']=len(words)
        frame['state_changes']=[[i,hex(word)] for i,word in enumerate(words) if previous[i]!=word]
        previous=words
        stream.write((json.dumps(frame,separators=(',',':'))+'\n').encode())

def decode_frames(stream):
    words=[]
    for line in stream:
        frame=json.loads(line)
        width=frame.pop('state_width')
        if not words:words=[0]*width
        if len(words)!=width:raise ValueError('State width changed mid-episode')
        for i,word in frame.pop('state_changes'):
            if not 0<=i<width:raise ValueError('Invalid state coordinate')
            words[i]=int(word,16)
        frame['state']=base64.b64encode(struct.pack('<%dQ'%width,*words)).decode()
        validate_witness(frame)
        yield frame

def write_witness(target, module, job, row):
    if module.interface_signature().state_sha256!=MAC:raise ValueError('Mac reference identity differs')
    with target.open('xb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',filename='',mtime=0,compresslevel=6) as out:
        encode_frames(out,observations(module,job,row))

def diagnose(index, output, module, job, mac_row):
    from experiments.sa_calibration_round7.development_pairs.registered_unified_candidate import campaign
    ix,raw=campaign.worker(job,EDITION,2000)
    row=json.loads(raw)
    if ix!=index or row['seed']!=job['seed'] or row['strategy']!=job['strategy'] or row['process_rng']['process_initial_words']!=job['process_rng']['initial_words']:
        raise ValueError("The Linux worker used different inputs")
    if not row['determinism']['matched'] or row['determinism']['repeat_trace_sha256']!=row['trace_sha256']:
        raise ValueError("The Linux policy did not repeat its first trace")
    document(output/f'LOCAL_ROW_{index}.json',row)
    first=None
    with gzip.open(witness_path(index),'rt') as reader:
        cumulative=hashlib.sha256()
        checked=0
        live=iter(observations(module,job,row))
        for n,mac in enumerate(decode_frames(reader)):
            if mac['action']!=(mac_row['actions'][n] if n<len(mac_row['actions']) else None):
                raise ValueError('The Mac witness uses different policy actions')
            cumulative.update(bytes.fromhex(mac['frame']))
            current=next(live,None)
            if current is None:
                if first is None:first=dict(decision=n,kind='Linux trace ended',mac=mac['page'])
                continue
            checked+=1
            if first is None:
                diff=compare(mac,current)
                if diff:
                    first=dict(decision=n,prior_action=mac_row['actions'][n-1] if n else None,
                               mac_page=mac['page'],linux_page=current['page'],differences=diff,
                               mac_fingerprint=mac['frame'],linux_fingerprint=current['frame'])
        for current in live:
            if first is None:first=dict(decision=checked,kind='Mac trace ended',linux=current['page'])
        if n!=len(mac_row['actions']) or cumulative.hexdigest()!=mac_row['trace_sha256']:
            raise ValueError("Mac witness does not reproduce the original full route")
    result=dict(index=index,inputs=job,runtime_platform=platform.system(),runtime_identity=module.interface_signature().state_sha256,
                mac_identity=MAC,mac_trace=mac_row['trace_sha256'],linux_trace=row['trace_sha256'],
                compared_decisions=checked,first_difference=first)
    document(output/f'FIRST_{index}.json',result)
    print(index,'first difference',first and first['decision'],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--linux-hand',type=Path)
    p.add_argument('--registered-frontier',type=Path)
    p.add_argument('--write-mac-witness',action='store_true')
    p.add_argument('--index',type=int,choices=tuple(ROUTES),required=True)
    args=p.parse_args()
    runtime,output=args.runtime.resolve(),args.output.resolve()
    if not __debug__ or not runtime.is_dir() or probe.inside(runtime,probe.REPO) or probe.inside(probe.REPO,runtime):
        p.error("Use an independent runtime with assertions enabled")
    if probe.inside(output,runtime) or probe.inside(runtime,output) or probe.inside(output,probe.REPO):
        p.error("Choose a separate evidence directory outside the release and runtime")
    output.mkdir(parents=True,exist_ok=True)
    if platform.system()=='Linux':
        if args.write_mac_witness or not args.linux_hand:p.error("Linux requires --linux-hand")
        build=Path(tempfile.mkdtemp(prefix='diagnostic-build-',dir=output))
        status={}
        try:probe.run(runtime,build,False,status,args.linux_hand.resolve(),True,args.registered_frontier.resolve() if args.registered_frontier else None)
        finally:document(build/'STATUS.json',status)
    elif platform.system()=='Darwin':
        os.chdir(runtime);sys.dont_write_bytecode=True
        sys.path[:0]=[str(runtime/q) for q in ('.','scripts','src','build','vendor/sts-lightspeed-toolkit')]
    else:p.error("Use the registered Linux or Mac runtime")
    module=importlib.import_module(EDITION)
    job,mac_row=load_reference(args.index)
    if args.write_mac_witness:
        write_witness(output/witness_path(args.index).name,module,job,mac_row)
        print(args.index,mac_row['trace_sha256'],flush=True)
    else:diagnose(args.index,output,module,job,mac_row)

if __name__=='__main__':main()
