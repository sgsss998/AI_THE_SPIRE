"""Pair two retail recordings up to their common end, preserving the identity of duplicate cards."""
import json
from pathlib import Path
from ... import campaign
from ...background_native.development_start import HERE as NATIVE
from . import observer

def consistent(x,y,forward,reverse,path=''):
    if type(x)!=type(y):return path
    if isinstance(x,dict):
        if x.keys()!=y.keys():return path+'.fields'
        for key in x:
            at=path+'.'+key
            if key=='uuid' and isinstance(x[key],str) and isinstance(y[key],str):
                if forward.setdefault(x[key],y[key])!=y[key] or reverse.setdefault(y[key],x[key])!=x[key]:return at
            else:
                result=consistent(x[key],y[key],forward,reverse,at)
                if result:return result
    elif isinstance(x,list):
        if len(x)!=len(y):return path+'.length'
        for i,(a,b) in enumerate(zip(x,y)):
            result=consistent(a,b,forward,reverse,path+'['+str(i)+']')
            if result:return result
    elif x!=y:return path
    return None

def journal(path):return [json.loads(line) for line in path.read_text().splitlines()]

def audit(first,second):
    a,b=(journal(p/'ACTIONS.jsonl') for p in (first,second))
    forward,reverse={},{}
    differences=[]
    checked=0
    for x,y in zip(a,b):
        if (x['index'],x['aid'],x['command'])!=(y['index'],y['aid'],y['command']):
            differences.append(dict(index=x['index'],field='actual command'));break
        for phase in ('before','after'):
            old,new=(r[phase]['raw'] for r in (x,y))
            mismatch=consistent(old['game_state'],new['game_state'],forward,reverse,'game')
            if mismatch is None and set(old['available_commands'])!=set(new['available_commands']):mismatch='available_commands'
            if mismatch:
                differences.append(dict(index=x['index'],phase=phase,field=mismatch));break
        if differences:break
        checked+=1
    return dict(original_actions=len(a),replay_actions=len(b),matching_actions=checked,
                all_original_commands_and_states_matched=checked==len(a),card_identity_pairs=len(forward),
                first_difference=next(iter(differences),None))

if __name__=='__main__':
    import sys
    first=NATIVE/'development/random08/recording'
    second=first.parent/sys.argv[1]
    result=audit(first,second)
    print(result)
    if (second/'RESULT.json').exists():
        result['original']=campaign.sha(first/'ACTIONS.jsonl')
        result['retry']=campaign.sha(second/'ACTIONS.jsonl')
        campaign.write(observer.HERE/('PREFIX_'+second.name+'.json'),result)
