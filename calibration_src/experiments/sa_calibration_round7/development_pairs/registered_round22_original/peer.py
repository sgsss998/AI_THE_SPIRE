import json, os, selectors, sys, time
from pathlib import Path

# ORIGINAL_SIGNATURE


def run(root):
    config = json.loads((root / 'plan').read_bytes())
    prefix, mode = config['prefix'], config['mode']
    watch = mode in ('fungus', 'fungus_wait', 'slime_target')
    states, sent, last, started = [], 0, {}, False
    poll = selectors.DefaultSelector()
    poll.register(sys.stdin, selectors.EVENT_READ)
    deadline, next_poll, buffer = time.monotonic() + 120, 0, b''
    def frames():
        file = root / 'updates'
        if not file.is_file():
            return []
        return [json.loads(line) for line in file.read_bytes().splitlines() if line.endswith(b'}')]
    def save(status):
        tmp = root / 'result.tmp'
        tmp.write_text(json.dumps(dict(status=status,prefix=sent,states=states,last=last,updates=frames(),rows=[])))
        tmp.replace(root / 'result')
    def record(label, q, command=None):
        step = dict(label=label, raw=q)
        if watch:
            observed = frames()
            step['frame'] = observed[-1]['frame'] if observed else 0
        if command:
            step['command'] = command
            print(command,flush=True)
        states.append(step)
    print('ready',flush=True)
    while time.monotonic() < deadline:
        if time.monotonic() >= next_poll:
            print('state',flush=True)
            next_poll=time.monotonic() + (.1 if sent >= len(prefix) else .8)
        if not poll.select(.1):
            continue
        buf = os.read(sys.stdin.fileno(),65536)
        if not buf:
            break
        buffer += buf
        while b'\n' in buffer:
            line,_,buffer=buffer.partition(b'\n')
            try:
                q=json.loads(line)
            except ValueError:
                continue
            if q.get('error'):
                last={'error':q['error']}
                return save('rejected')
            if not q.get('ready_for_command'):
                continue
            if not q.get('in_game'):
                if not started and 'start' in q['available_commands']:
                    print('start THE_SILENT 20 '+config['display'],flush=True)
                    started=True
                continue
            if sent<len(prefix):
                wanted=prefix[sent]
                if signature(q)!=signature(wanted['before']['raw']):
                    last={'at':sent+1,'different':[k for k,(a,b) in enumerate(zip(signature(q),signature(wanted['before']['raw']))) if a!=b]}
                    continue
                print(wanted['command'],flush=True)
                sent+=1
                deadline=time.monotonic()+100
                continue
            g=q['game_state'];b=g.get('combat_state') or {};screen=g['screen_type']
            sel=g['screen_state'].get('selected') or []
            pot=[c['id'] for c in g['potions']]
            if not states:
                if signature(q)!=signature(prefix[-1]['after']['raw']):
                    continue
                if watch:
                    armed=root/'armed'
                    if not armed.exists():
                        armed.write_bytes(b'1')
                        continue
                    if not frames():
                        continue
                    cmd='play 5 '+('1' if mode=='slime_target' else '0')
                elif mode in ('use_potion','discard_potion'):
                    cmd='potion '+('use' if mode=='use_potion' else 'discard')+' 0'
                else:
                    # A physical hand hotkey versus removing the selected physical card.
                    cmd='key CARD_5' if mode=='replace_forethought' else 'key CANCEL'
                record('before',q,cmd)
                deadline=time.monotonic()+55
                continue
            if watch:
                actors=b.get('monsters',[])
                if len(actors)!=2:
                    continue
                if len(states)==1:
                    if screen!='NONE' or any(c['id']=='Glass Knife' for c in b['hand']):
                        continue
                    if mode=='fungus_wait':
                        record('after_attack',q)
                    else:
                        record('after_attack',q,'play 3')
                    continue
                if states[-1]['label']=='after_attack' and 'command' not in states[-1]:
                    if len(frames()) < states[-1]['frame']+120 or actors[0]['powers']:
                        continue
                    record('elapsed',q,'play 3')
                    continue
                if screen=='HAND_SELECT' and not sel and states[-1]['command']=='play 3':
                    record('hand',q,'key CARD_2')
                elif screen=='HAND_SELECT' and sel and states[-1]['command']=='key CARD_2':
                    record('selected',q,'key CONFIRM')
                elif screen=='NONE' and states[-1]['command']=='key CONFIRM':
                    record('confirmed',q)
                    return save('settled')
            elif mode in ('use_potion','discard_potion'):
                if pot[0]!='Potion Slot':
                    continue
                if len(states)==1:
                    if screen!='CARD_REWARD' or 'choose' not in q['available_commands']:
                        continue
                    record('after_second_potion',q,'choose 0')
                    continue
                if signature(q)==signature(states[-1]['raw']):
                    continue
                record('after_choice',q)
                return save('settled')
            elif signature(q)!=signature(states[0]['raw']):
                record('physical_response',q)
                return save('settled')
    return save('timeout')


if __name__=='__main__':
    run(Path(sys.argv[1]))
