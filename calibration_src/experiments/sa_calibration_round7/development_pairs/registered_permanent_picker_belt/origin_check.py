"""Compare the exact discard UUID on the first original input, and replay five unregistered plays as negative controls."""
from collections import Counter
from . import source,complete,memory

def run():
    sig=complete.interface_signature().state_sha256
    counts=Counter()
    controls=[]
    for path in sorted(source.HERE.glob('CAUSAL_*_0.json')):
        case=source.files.read(path)
        for step,(before,after) in enumerate(zip(case['rows'],case['rows'][1:])):
            words=before['command'].split()
            if words[0]!='play' or before['screen']!='NONE' or after['screen']!='NONE':continue
            old=before['witness'];new=after['witness']
            played=old['hand'][int(words[1])-1]
            if [c[0] for c in new['discard']]!=[c[0] for c in old['discard']]+[played[0]]:continue
            airborne=[v['uuid'] for v in after['souls']['bodies'] if v['group']=='DISCARD_PILE' and not v['done']]
            same=airborne==[played[0]]
            counts[played[1],same]+=1
            if played[1] in memory.TRACED_DISCARDS:
                assert same,(path.name,words,airborne,played)
                continue
            if len(new['discard'])<=1 or 'LiquidMemories' not in new['belt'] or 'Potion Slot' in new['belt']:continue
            i=case['spec'][0];fixture=source.files.read(source.HERE/f'CASE_{i}.json')
            prefix=fixture['prefix'][:case['start']+step+1]
            engine,session,frame=source.old.hand.replay(complete,fixture['job'],prefix)
            assert not frame.action_gaps and not engine._memory_belt_origin_checked,(i,played,frame.action_gaps)
            frame=source.old.hand.step(session,frame,70+new['belt'].index('LiquidMemories'))
            assert frame.page==memory.single.PAGE and memory.GAP in frame.action_gaps and not frame.supported_actions[223],(i,frame.page,frame.action_gaps)
            controls.append(dict(case=i,step=len(prefix),card=played[1],uuid=played[0],after_legal_input=frame.page,retained_gap=frame.action_gaps))
    assert counts['Neutralize',True] and counts['Neutralize',False] and {x['case'] for x in controls}=={2071,2564,4948,5690,7896}
    out=dict(signature=sig,original_uuid_checks=[dict(card=k,only_its_uuid_airborne=s,count=n) for (k,s),n in sorted(counts.items())],unregistered_input_negatives=controls)
    source.files.write(source.HERE/'replays'/sig/'ORIGIN_CHECK.json',out)
    print('physical origins and five public negative cases verified',sig,flush=True)
if __name__=='__main__':run()
