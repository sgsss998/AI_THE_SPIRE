"""Assign only evidenced raw discrepancies, preserving every original row and all unbound differences."""
from collections import Counter
from . import source,pairs

def run(folder):
    p=source.HERE;io=source.campaign;doc=io.read(p/f'TRAJECTORY_{folder}.json');base=p/folder
    raw=pairs.records(base/'ACTIONS.jsonl.gz');hands={h['native']:h for h in doc['controlled_hand_positions']}
    captures={r['data']['capture_id']:r['data']['pre'] for r in pairs.records(base/'native_oracle.jsonl.gz') if r['kind']=='native_capture'}
    events=[];unbound=[]
    for line in doc['differences']:
        j=line['native'];snap=raw[j]['before'] if j<len(raw) else raw[-1]['after'];g=snap['raw']['game_state']
        monsters=g.get('combat_state',{}).get('monsters',[]);fields=line['fields']
        for key,v in fields.items():
            model=v['model'];original=v['original'];rule=None;info=None
            if key=='hand' and j in hands and Counter(map(tuple,model))==Counter(map(tuple,original)):
                h=hands[j];rule='raw hand order; encoded physical rows and selected UUIDs verified'
                info=dict(hand=h['hand'],selected=h['selected'])
            if key=='relics' and len(model)==len(original) and all(a==b or (a==['neowslament',-1] and b==['neowslament',-2]) for a,b in zip(model,original)):
                counters=[]
                for other in raw[:j+1]:
                    for relic in other['before']['raw']['game_state']['relics']:
                        if relic['id']=='NeowsBlessing' and (not counters or counters[-1]!=relic['counter']):counters.append(relic['counter'])
                if counters==[3,2,1,-2]:rule='exhausted Neow counter';info=dict(original=counters,model_final=-1)
            gone=[(k,m['id']) for k,m in enumerate(monsters) if m['current_hp']==0 and m['is_gone'] and not m['half_dead']]
            if key=='corpse_powers' and len(original)==len(model)==len(gone) and gone and all(n in ('FungiBeast','AcidSlime_M') for _,n in gone):
                rule='power remnants on an original dead non-resurrecting entity';info=gone
            if key=='fungus_hp_spores_strength' and gone and len(model)==len(original)==len(monsters):
                if all(a==b or (a[0]==b[0]==monsters[k]['current_hp']==0 and (k,'FungiBeast') in gone) for k,(a,b) in enumerate(zip(model,original))):
                    rule='fungus power remnants at zero HP';info=gone
            if key=='all_living_monster_powers' and len(monsters)==1 and monsters[0]['id']=='Lagavulin':
                phase=doc.get('lagavulin',{}).get(str(j),{});cap=snap['raw']['capture_alignment']['capture_id'];obj=captures[cap]['monsters'][0]
                original_amounts={c['id'].lower():c['amount'] for c in monsters[0]['powers']}
                source_amounts={c['id'].lower():c['amount'] for c in obj['powers']}
                types={'Metallicize':'MetallicizePower','Weakened':'WeakPower'}
                verified=all(c['class']=='com.megacrit.cardcrawl.powers.'+types.get(c['id'],'') for c in obj['powers'])
                if (phase.get('matched') and phase.get('expected')==phase.get('encoded')==1 and phase['capture']==cap and obj['intent_visible']
                        and verified and original_amounts==source_amounts and original==[original_amounts] and model==[dict(original_amounts,asleep=1)]):
                    rule='sleep phase verified from real Lagavulin move 5 and encoded S';info=phase
            dest=events if rule else unbound
            dest.append(dict(native=j,model=line['model'],field=key,reason=rule,evidence=info))
    out=dict(run=folder,source=io.sha(p/f'TRAJECTORY_{folder}.json'),counts=dict(Counter(v['reason'] for v in events)),classified=events,unresolved=unbound)
    io.write(p/f'EXPLANATIONS_{folder}.json',out);print(folder,len(events),len(unbound),flush=True)
    return out

if __name__=='__main__':
    import sys
    for folder in sys.argv[1:]:run(folder)
