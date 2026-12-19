"""Certify an attack on the seventh original Gremlin object by replaying the signed physical frames."""
from pathlib import Path
from ...seven_runner import gate as previous
from ...deep_state.roster_offers import gate as snake
from ...episode import fingerprint
from ...background_native.offscreen_probe import RETAIL
from ..following_combat.capture import replay, step
from ..registered_hand_bottle_rules.bark import receipts
from ..gremlin_second_summon import audit as rally
from ..gremlin_second_summon.session import death
from ... import campaign as files

ORIGINAL = Path(rally.__file__).parent / 'ORIGINAL_6.json'
ID = rally.IDS['GREMLIN_LEADER'] + 1


def is_leader(receipt):
    actor=receipt.get('actor')
    return bool(actor) and actor[0]==ID


def observed(frame,engine):
    assert rally.seven(frame) and not rally.occupants(frame)
    visible = [list(r[:7]) for r in rally.rows(frame.state.vector)]
    physical = death.r3.ordinary.observer().inspect(engine._source._env)
    assert list(physical['physical_order']) == list(rally.ORDER)
    assert tuple(m['id'] for m in physical['rows']) == rally.EXPECTED
    assert physical['steps'] == frame.engine_steps
    for position,storage in enumerate(rally.ORDER):
        if storage<0:
            assert visible[position][4:7]==[1,0,0]
        else:
            actor=physical['rows'][storage]
            assert visible[position][:4]==[rally.IDS[actor['id']]+1,actor['hp'],actor['max'],actor['block']]
            assert bool(visible[position][6])==bool(actor['targetable'])
    return visible


def verify_row(row, shape, edition, job):
    extended=row.get('extended_actions') or []
    special=[r for r in extended if is_leader(r)]
    def standard(r):return receipts.verify_extra(r,shape,snake.verify_extra)
    if not special:
        standard(row)
        return []
    assert row['model_interface']==dict(version=shape.version,actions=shape.actions,observation=shape.width)
    assert [(r['index'],r['action']) for r in extended]==[(i,a) for i,a in enumerate(row['actions']) if a>=193]
    for item in extended:
        if not is_leader(item):
            standard(dict(model_interface=row['model_interface'],actions=[item['action']],extended_actions=[dict(item,index=0)]))
    by_index={r['index']:r for r in special}
    reference=files.read(ORIGINAL);first,last=reference['rows'][0],reference['rows'][-1]
    assert reference['source']==RETAIL and reference['status']=='settled' and reference['target']==6
    assert [a['id'] for a in first['objects']]==['GremlinFat','GremlinFat','GremlinThief','GremlinWarrior','GremlinFat','GremlinWarrior','GremlinLeader']
    assert reference['damage']==[0,0,0,0,0,0,6] and last['hp'][-1]==first['hp'][-1]-6
    engine,session,frame=replay(edition,job,[])
    evidence=[]
    for i,action in enumerate(row['actions'][:max(by_index)+1]):
        if i not in by_index:
            frame=step(session,frame,action)
            continue
        item=by_index[i];address=previous.coordinates.decode(action)
        assert address is not None and address.target==6 and address.kind=='play'
        assert (item['operation'],item['target'],item['item'])==(address.kind,address.target,address.item)
        start=observed(frame,engine);assert start[6]==item['actor'] and start[6][6] and start[6][1]>0
        assert frame.supported_actions[action] and fingerprint(frame).hex()==item['source']
        after=step(session,frame,action);end=observed(after,engine)
        assert fingerprint(after).hex()==item['after'] and item['source']!=item['after']
        assert all(z[:3]==w[:3] for z,w in zip(start[:6],end[:6],strict=True))
        assert start[6][0]==end[6][0] and start[6][2]==end[6][2] and start[6][1]>end[6][1]
        evidence.append(dict(index=i,action=action,target=6,stored_target=3,source=item['source'],after=item['after'],
                             original_target_sha256=files.sha(ORIGINAL),before_hp=start[6][1],after_hp=end[6][1]))
        frame=after
    return evidence
