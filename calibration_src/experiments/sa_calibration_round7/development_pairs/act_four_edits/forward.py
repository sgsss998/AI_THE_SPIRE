"""Predict physical exhaust UUIDs from the pre-discard hand and the actual runtime profile."""
import gzip,json
from .paired import HERE,campaign
MASK=(1<<48)-1
MULT=0x5DEECE66D

def shuffle(hand,state):
    items=list(hand)
    for bound in range(len(items),1,-1):
        while True:
            state=(state*MULT+11)&MASK
            bits=state>>17
            if bound&(bound-1)==0:
                index=bound*bits>>31
                break
            index=bits%bound
            if bits-index+bound-1<1<<31:break
        items[bound-1],items[index]=items[index],items[bound-1]
    return state,[x for x in reversed(items) if x['ethereal']]

def predict(before):
    enabled=before['installed_fixes']
    state=((before['run_seed']+55*before['floor']+before['turn'])^MULT)&MASK if enabled else before['internal_seed_48']
    return shuffle(before['hand'],state)

def run():
    trials=[]
    for fn in sorted(HERE.glob('heart-*-*-retail.json.gz')):
        with gzip.open(fn,'rt') as fd:g=json.load(fd)
        turns=g.get('collection_trace') or []
        if not turns or 'installed_fixes' not in turns[0]:continue
        rows=g['rows']
        record=dict(file=fn.name,sha=campaign.sha(fn),turns=[])
        for i,t in enumerate(turns):
            state,pred=predict(t)
            before=next(j for j in rows if j['command']=='end' and j['snapshot']['game_state']['combat_state']['turn']==t['turn'])
            after=rows[before['index']+1]
            exhaust=lambda r:r['snapshot']['game_state']['combat_state']['exhaust_pile']
            known=exhaust(before);reveal=exhaust(after)
            ids=lambda xs:[(x['id'],x['uuid']) for x in xs]
            assert ids(known)+ids(pred)==ids(reveal)
            if i+1<len(turns):
                assert turns[i+1]['internal_seed_48']==(t['internal_seed_48'] if t['installed_fixes'] else state)
            record['turns'].append(dict(turn=t['turn'],fixes=t['installed_fixes'],predicted=ids(pred),observed=ids(reveal[len(known):]),source_clock=t['internal_seed_48'],predicted_stream_after=t['internal_seed_48'] if t['installed_fixes'] else state))
        trials.append(record)
    assert len(trials)>=4
    campaign.write(HERE/'FORWARD.json',dict(trials=trials))
if __name__=='__main__':run()
