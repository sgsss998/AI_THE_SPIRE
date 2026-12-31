"""Use the actual slot pressed in the original game; compare the entire remaining menu and resulting wallet, belt and deck."""
from . import edition,capture
from ..following_combat.capture import replay,step,legal
from ...event_results.session import deck

def translate(f,owner,ids):
    options=[]
    for a,(kind,slot) in sorted(owner.choices.items()):
        if not 110<=a<170:continue
        if kind=='gold':name='stolen_gold' if owner.amounts.gold[slot][1] else 'gold'
        elif kind=='open':name='card'
        elif kind=='card':name=ids[int(owner.rows[slot][1])-1].lower()
        elif kind=='bowl':name='bowl'
        else:name=kind
        options.append((name,a))
    return options
def run(i,name):
    doc=capture.campaign.read(capture.HERE/f'ORIGINAL_{i}_{name}.json')
    case=capture.campaign.read(capture.HERE/f'INPUT_{i}.json')
    e,s,f=replay(edition,case['job'],case['inputs'])
    ids=e._source._backend.CARD_IDS
    result=[]
    for j,row in enumerate(doc['rows']):
        v=f.state.vector;raw=e._raw.raw_base
        assert list(v[:4])==[row['hp'],row['max_hp'],row['gold'],row['floor']],(i,j,v[:4],row['gold'])
        belt=[capture.POTIONS.get(k,'Potion Slot') for k in raw[17:17+int(raw[16])]]
        assert belt==[x[0] for x in row['belt']],(i,j,belt,row['belt'])
        assert [[ids[k-1],u] for k,u in deck(raw)]==[r[:2] for r in row['deck']]
        assert f.policy_mask==f.supported_actions and not f.action_gaps,(i,j,f.page,f.action_gaps,legal(f))
        owner=e._inner.delegate._reward
        if j==len(doc['rows'])-1:
            assert row['screen']=='MAP' and int(v[6])==5
            break
        assert row['screen']==f.page
        options=translate(f,owner,ids)
        if row['screen']=='CARD_REWARD':
            names=[a[0] for a in options];real=[r[0].lower() for r in row['cards']]+(['bowl'] if row['bowl'] else [])
            assert names==real and row['skip'] and 177 in legal(f),(i,j,names,real)
            assert [[ids[int(r[1])-1],r[2]] for r in owner.rows if r[0]==1]==[c[:2] for c in row['cards']]
        else:assert [k for k,a in options]==row['options'],(i,j,options,row['options'])
        cmd=row['cmd'];aid=options[int(cmd.split()[1])][1] if cmd.startswith('choose ') else {'proceed':171,'skip':177}[cmd]
        assert aid in legal(f)
        result.append(dict(action=aid,command=cmd,page=f.page,menu=options,hp=list(v[:3])))
        f=step(s,f,aid)
    return result
if __name__=='__main__':
    import sys
    i=int(sys.argv[1])
    for name in sys.argv[2:] or ('bowl','card','pass'):
        capture.campaign.write(capture.HERE/f'PAIRED_{i}_{name}.json',dict(signature=edition.interface_signature().state_sha256,
              retail=capture.campaign.sha(capture.HERE/f'ORIGINAL_{i}_{name}.json'),rows=run(i,name)))
