"""Read actual legal controls in the original client; request one mapped command from the replay controller."""
import json
import sys
import time
from pathlib import Path
import original_peer as wire

def main(root):
    out=Path(json.loads((root/'instructions.json').read_bytes())['output'])
    exchange=out/'exchange'
    def choose(snapshot,previous,tools):
        j=previous['index'] if previous else 0
        raw=snapshot['raw'];game=raw['game_state'];ss=game['screen_state'];rights=raw['available_commands']
        hand=game['screen_type']=='HAND_SELECT' and not isinstance(ss.get('selection_actions'),dict)
        if hand:
            legal=[]
            if 'choose' in rights and len(ss['selected'])<ss['max_cards']:legal.extend(range(110,110+len(ss['hand'])))
            if 'confirm' in rights and (ss['selected'] or ss.get('can_pick_zero')):legal.append(172)
        else:legal=list(tools[1](raw))
        actions={n:tools[0].from_id(n) for n in legal};keys={};candidates=[]
        for n,action in actions.items():
            command=action.to_command()
            if hand:
                if n==172:proof=dict(type='confirm')
                else:
                    i=n-110;c=ss['hand'][i]
                    proof=dict(type='choose',choice_index=i,object_id=c['id'],object_uuid=c['uuid'])
                keys[n]=wire.encode(snapshot,n,proof);command=keys[n].command
            if command.split()[0] in rights:candidates.append([n,command])
        req=exchange/f'request-{j}'
        tmp=req.with_suffix('.partial');tmp.write_text(json.dumps(dict(snapshot=snapshot,legal=legal,commands=candidates)));tmp.replace(req)
        response=exchange/f'response-{j}'
        deadline=time.monotonic()+60
        while not response.exists():
            if time.monotonic()>deadline:raise TimeoutError('model did not answer')
            time.sleep(.03)
        answer=json.loads(response.read_bytes())
        if 'status' in answer:
            tmp=out/'PEER_RESULT.partial';tmp.write_text(json.dumps(answer));tmp.replace(out/'PEER_RESULT.json');raise SystemExit(0)
        n=answer['aid']
        return n,dict(candidates)[n],keys.get(n),actions[n],legal,'matched registered development action'
    wire.select_action=choose
    wire.main(root)
if __name__=='__main__':main(Path(sys.argv[1]))
