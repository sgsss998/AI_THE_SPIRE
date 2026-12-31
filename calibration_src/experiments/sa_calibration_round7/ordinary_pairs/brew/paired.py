"""Exercise the same starting seed, selected card, potion slot and original inventory fixture."""
import json
from tempfile import TemporaryDirectory
from . import session,candidate
from ... import campaign,physical_cards_and_bronze as base
from ...wall.verify import legal,step
from ...combat_edges.last_stops.choices.session import cards

def run():
    source=campaign.read(session.HERE/'ORIGINAL.json')
    assert source['fixture'] and source['fixture_inventory']==['EntropicBrew','Potion Slot']
    path=session.HERE.parents[3]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl'
    assert campaign.sha(path)==source['prefix_journal']
    actions=[json.loads(line)['aid'] for line in path.open()][:60]
    ed=candidate.wrap(base)
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(15)
    for a in actions[:-1]:f=step(s,f,a)
    capture=e._source._capture
    with TemporaryDirectory() as tmp:
        injector=session.belt.build(tmp,session.HERE/'fixture.cpp','_r7_seed15_brew_fixture')
    def staged():
        injector.fork(e._source._env)
        return capture()
    e._source._capture=staged
    try:f=step(s,f,actions[-1])
    finally:e._source._capture=capture
    frames=[]
    initial=cards(e)
    labels={p['wire']:p['id'] for p in session.effects.POOL}
    labels[0]='Potion Slot'
    for i,a in enumerate((70,172,None)):
        v=f.state.vector;real=source['potion'][i]['state']
        belt=[labels[n] for n in v[17:19]]
        assert belt==real['belt'] and v[0]==real['hp'] and v[2]==real['gold'] and v[3]==real['floor']
        assert v[901]==real['energy'] and v[994]==real['monsters'][0][1]
        assert (v[905]==2)==(real['screen']=='HAND_SELECT')
        pack=cards(e)
        if i==1:assert pack==initial
        frames.append(dict(belt=belt,health=v[0],energy=v[901],enemy_hp=v[994],selection=v[26:29],
                           grants=[labels[k-session.GRANT] for k in v[session.START:session.START+50] if k>session.GRANT],
                           hand=[(r[0],r[1]) for r in pack[0]],actions=legal(f)))
        if a is not None:f=step(s,f,a)
    assert frames[1]['grants']==frames[2]['belt']==['SneckoOil','SpeedPotion']
    campaign.write(session.HERE/'PAIRED.json',dict(edition=base.__name__+candidate.TAG,ref=campaign.sha(session.HERE/'ORIGINAL.json'),frames=frames))
    print(frames[1]['grants'],frames[2]['belt'],flush=True)
if __name__=='__main__':run()
