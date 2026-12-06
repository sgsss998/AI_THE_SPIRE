import gzip,json,sys
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ... import campaign
from ..combined_combat_belts import edition as parent
from ..combined_combat import native_compare
from ..hexaghost_burn.compare import compose
from ..hexaghost_burn.probe import SOURCE
from . import session,edition
HERE=Path(__file__).resolve().parent
def original(hp):
    result=json.load(gzip.open(HERE/f'original-hp{hp}.json.gz'));assert result['status']=='settled'
    out=[]
    for row in result['rows']:
        g=row['snapshot']['game_state'];c=g['combat_state'];m=c['monsters'][0]
        out.append(dict(hp=c['player']['current_hp'],block=c['player']['block'],turn=c['turn'],move=m['move_id'],
             damage=m['move_adjusted_damage'],hits=m['move_hits'],screen=g['screen_type'],physical=row['physical']))
    return out
@lru_cache
def twins():
    with TemporaryDirectory() as temp:return session.build(temp,HERE/'twins.cpp','_r7_hex_terminal_twins')
def trial(source,hp,block):
    clone=twins().clone(source,hp,block)
    before=session.kernel().inspect(clone);pre=twins().row(clone);receipt=session.kernel().begin(clone,clone.steps)
    assert receipt is not None and clone.is_valid(80) and clone.step(80)
    premature=session.kernel().inspect(clone);old=twins().row(clone)
    changed=session.kernel().settle(clone,receipt)
    after=session.kernel().inspect(clone);new=twins().row(clone)
    if hp in (3,7):
        src,dest=original(hp)
        assert pre[:3]==[hp,block,src['turn']-1] and pre[4:]==[src['damage'],src['hits']],(hp,pre,src)
        assert new[0]==dest['hp'] and new[4:]==[dest['damage'],dest['hits']],(hp,new,dest)
        assert after[6]==dest['physical'][4] and after[8]-before[8]==dest['physical'][5]-src['physical'][5]
    if hp==3:
        assert changed and before[4:7]==after[4:7] and old[4:]==[9,6] and new[4:]==[12,1]
    elif hp==7:
        assert not changed and old==new and after==premature and new[2]==15
    elif hp==1 and block==0:
        assert not changed and clone.done and before[4:7]==after[4:7] and old==new
    return dict(health=hp,block=block,before=before,raw_after=premature,settled=after,public_before=pre,old_public=old,public_after=new,correction=changed)
def run(runtime,save):
    actions=[json.loads(s) for s in (SOURCE/'ACTIONS.jsonl').read_text().splitlines()];row=actions[-1]
    assert row['index']==213 and row['aid']==170 and row['command']=='end'
    keys={tuple(row[p][i] for i in ('session','sequence')):p for p in ('before','after')};seen={};branches=[]
    later={}
    for action in actions:
        snap=action['before'];g=snap['raw']['game_state'];c=g.get('combat_state') or {};actors=c.get('monsters',[])
        if action['command']=='end' and actors and actors[0]['id']=='Hexaghost' and actors[0]['move_id']==4 and action['index']<213:
            dest=action['after'];later[dest['session'],dest['sequence']]=action['index']
    covered={}
    factory=native_compare.methods.make_comparator
    def make(signature):
        compare=factory(signature)
        def checked(engine,frame,snapshot):
            issues=compare(engine,frame,snapshot)
            k=snapshot['session'],snapshot['sequence'];phase=keys.get(k)
            if k in later:
                g=snapshot['raw']['game_state'];a=g['combat_state']['monsters'][0]
                covered[later[k]]=dict(hp=g['current_hp'],original=[a['move_id'],a['move_adjusted_damage'],a['move_hits']],
                                       model=[int(x) for x in frame.state.vector[1000:1003]],mismatches=issues)
                assert g['current_hp']>0 and 'incoming' not in issues and 'enemy_intents' not in issues
            if phase:
                env=engine._source._env;v=frame.state.vector
                seen[phase]=dict(hp=v[0],block=v[900],public=list(v[1000:1003]),native=issues,physical=session.kernel().inspect(env))
                if phase=='before' and save and not branches:
                    for hp,b in ((3,10),(7,10),(1,0)):branches.append(trial(env,hp,b))
            return issues
        return checked
    with patch.object(native_compare.methods,'make_comparator',make):
        result=compose(native_compare).adjudicate(SOURCE,runtime.__name__,True)
    assert set(seen)=={'before','after'},seen
    if save:
        assert seen['before']['public']==seen['after']['public']==[3,12,1] and not seen['after']['native'],seen
        assert seen['before']['physical'][4:7]==seen['after']['physical'][4:7]
        assert result['passing_in_measured_scope'] and result['first_problem'] is None and result['checked_original_inputs']==213,result['first_problem']
    else:
        assert seen['after']['native']['incoming']==dict(original=[[12,1]],model=[[9,6]])
    data=dict(signature=runtime.interface_signature().state_sha256,journal_sha256=result['journal_sha256'],
              focus=seen,twins=branches,surviving_sears=covered,replay=result)
    path=HERE/('RESULT.json' if save else 'PARENT.json');campaign.write(path,data)
    print(runtime.__name__,seen,'twins',len(branches),flush=True)
if __name__=='__main__':
    for rt,save in ((parent,False),(edition,True)):
        if len(sys.argv)==1 or sys.argv[1]==('candidate' if save else 'parent'):run(rt,save)
