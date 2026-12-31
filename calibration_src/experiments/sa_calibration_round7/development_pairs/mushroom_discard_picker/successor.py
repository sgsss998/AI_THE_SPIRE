"""Record the first actual reward boundary after the six-card retriever opens."""
from . import edition,original
from ..following_combat.capture import replay,step,legal
from ..mushroom_statue_loot.source import actors,previous,game,Unsupported

def run():
    data=original.campaign.read(original.HERE/'NATURAL.json');first=original.campaign.read(original.SOURCE)
    inputs=first['actions']+data['extra'];e,s,f=replay(edition,first['job'],inputs[:-1])
    before=dict(room=f.state.vector[3:10],hp=f.state.vector[:3],actor_rows=actors.enemy_receipt(e._source._env,f.engine_steps),page=f.page)
    f=step(s,f,inputs[-1]);v=f.state.vector;owner=e._inner.delegate;names=e._source._backend.CARD_IDS
    try:previous.Mushroom(owner._provider,owner._delegate)
    except Unsupported as exc:why=str(exc)
    else:why=None
    result=dict(signature=edition.interface_signature().state_sha256,job=first['job'],inputs=inputs,before=before,
        room=v[3:10],stats=v[:32],relics=game.relics(v),deck=game.deck(v),packet=e._raw.packet_sha256,physical=actors.enemy_receipt(e._source._env,f.engine_steps),
        menu=legal(f),page=f.page,why=why,goods=[dict(kind=r['kind_name'],slot=r['slot'],parameters=r['parameters'],name=names[int(r['parameters'][0])-1] if r['kind_name']=='CARD' else None) for r in e._raw.choice_metadata['choices']])
    original.campaign.write(original.HERE/'SUCCESSOR_REWARD.json',result);print(result['goods'],result['why'])
if __name__=='__main__':run()
