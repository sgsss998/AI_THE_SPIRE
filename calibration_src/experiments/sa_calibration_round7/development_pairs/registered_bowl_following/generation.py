"""Retain the room and independent pre-victory RNG words, rather than building an original offer from model output."""
from . import capture
from ..registered_looter_bowl import capture as theft
from ..following_combat.capture import replay,step

def run(i):
    case=capture.campaign.read(capture.HERE/f'CASE_{i}.json');job=case['job']
    e,s,f=replay(capture.edition,job,[])
    last=None
    for j,a in enumerate(case['inputs']):
        v=f.state.vector
        if j+15>=case['step'] and v[7] and v[6]==9:
            last=dict(index=j,words=theft.rng(e),before=list(v[:26]),action=a,room=list(v[3:10]))
        prev=f;f=step(s,f,a)
        if last and prev.state.vector[7] and not f.state.vector[7] and f.state.vector[6]==2:
            raw=e._raw.raw_base;names=e._source._backend.CARD_IDS
            last.update(post=capture.parent.rng(e),stats=list(raw[:26]),deck=[[names[k-1],u] for k,u in theft.deck(raw)],
                        held=[[theft.relic_class(theft.REL[k]),n] for k,n in theft.relics(raw)],
                        belt=[theft.POTIONS.get(v) for v in raw[17:17+int(raw[16])]],actors=capture.enemy_receipt(e._source._env,f.engine_steps),
                        items=[(c['kind_name'],c['parameters']) for c in e._raw.choice_metadata['choices']],
                        header=f.page)
    assert last and 'post' in last,(i,j,last)
    last.update(job=job,route=capture.campaign.sha(capture.HERE/f'CASE_{i}.json'))
    capture.campaign.write(capture.HERE/f'GENERATE_{i}.json',last)
    print(i,last['actors'],last['items'],last['belt'],flush=True)
if __name__=='__main__':
    for i in (1096,2499):run(i)
