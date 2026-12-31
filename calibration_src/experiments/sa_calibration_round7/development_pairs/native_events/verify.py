"""Branch the fifth original run before each room action and compare physical targets, rewards and RNG."""
import json
from hashlib import sha256
from pathlib import Path
from ... import campaign,episode,process_room_decisions as edition
from ...wall.verify import legal,step
from ...shop_range import session as items
from ...shop_range.followup import effects
from ...shop_range.audit import REL
from . import session

HERE=Path(__file__).parent
JOURNAL=campaign.HERE/'background_native/development/random05/recording/ACTIONS.jsonl'
SOURCE=campaign.HERE/'development_pairs/original-random05/process_room_decisions/COMPARISON.json'
PHASES={92:('REST_PROCEED',171),95:('OOZE_LEAVE',110),97:('FACE_INTRO',110),99:('FACE_LEAVE',110)}


def read():
    source=campaign.read(SOURCE)
    journal=[json.loads(s) for s in JOURNAL.open()]
    assert len(journal)==source['original_inputs']==211
    assert campaign.sha(JOURNAL)==source['journal_sha256']
    actions=[r['public_action'] for r in source['rows'][:101]]
    assert len(actions)==101 and all(type(a) is int for a in actions)
    return journal,actions,source['seed']


def position(seed,actions):
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(seed)
    for a in actions:f=step(s,f,a)
    return e,s,f


def stable(e,f):
    v=f.state.vector
    return dict(hp=v[0],max_hp=v[1],gold=v[2],floor=v[3],
                keys=list(v[12:15]),belt=list(v[17:17+int(v[16])]),relics=[REL[i] for i,c in items.relics(v)],
                deck_sha256=sha256(repr(effects.deck(v)).encode()).hexdigest(),
                rng=[list(r) for r in effects.reader().streams(e._source._env)])


def raw_digest(e):
    return sha256(episode.state_bytes(tuple(e._source._env.observe()))).hexdigest()


def native_label(raw):
    g=raw['game_state'];p=g['potions']
    return dict(hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],
                screen=g['screen_type'],choices=g.get('choice_list',[]),commands=raw['available_commands'],
                potions=[{'id':v['id'],'drink':v['can_use'],'drop':v['can_discard']} for v in p])


def branch(stage,button,action,seed,prefix):
    e,s,f=position(seed,prefix)
    bef=stable(e,f);raw_before=raw_digest(e)
    assert f.page==stage and legal(f)==sorted([70,105,button])
    if action==70:
        belt,hp,words=effects.expected_brew(f.state.vector,0,tuple(bef['rng'][0]))
    f=step(s,f,action)
    after=stable(e,f)
    if action==button:
        assert raw_digest(e)==raw_before and after==bef
        assert f.page=='DELEGATED' and f.state.vector[6]==(1 if stage=='FACE_INTRO' else 5)
    else:
        assert f.page==stage and not f.action_gaps
        assert all(bef[k]==after[k] for k in ('hp','max_hp','gold','floor','relics','deck_sha256'))
        if action==105:
            assert after['belt']==[0,0] and after['rng']==bef['rng'] and legal(f)==[button]
        else:
            assert tuple(after['belt'])==belt[:2] and after['hp']==hp and after['rng']==[list(words),bef['rng'][1]]
            assert legal(f)==sorted([button,70,105,106])
        before_continue=raw_digest(e)
        cleared=step(s,f,button)
        assert after==stable(e,cleared) and raw_digest(e)==before_continue and cleared.page=='DELEGATED'
    return dict(stage=stage,action=action,before=bef,after=after,after_page=f.page,after_controls=legal(f))


def material(seed,actions,rules):
    result=[]
    for code in (110,111,112):
        e,s,f=position(seed,actions[:98])
        assert f.state.vector[9]==session.FACE and legal(f)==[70,105,110,111,112]
        before=stable(e,f)
        clone=e._source._env.clone()
        assert clone.step(81+code-110)
        f=step(s,f,code);v=f.state.vector;after=stable(e,f)
        assert f.page=='FACE_LEAVE' and legal(f)==[70,105,110]
        assert tuple(clone.observe())==e._raw.raw_base
        if code==110:
            assert (after['hp'],after['gold'])==(before['hp']-max(1,int(before['max_hp'])//10),before['gold']+50)
            assert after['rng']==before['rng'] and after['relics']==before['relics']
        elif code==111:
            measured=next(r for r in rules['observations'] if r[:2]==['TRADE','0'])
            assert measured[2]=='SsserpentHead' and after['relics']==before['relics']+['SSSERPENT_HEAD']
            assert before['rng'][1]==[*map(int,measured[3:5]),0] and after['rng'][1]==list(map(int,measured[5:8]))
            assert before['rng'][0]==after['rng'][0] and after['hp']==before['hp'] and after['gold']==before['gold']
        else:
            assert before==after
        assert all(before[k]==after[k] for k in ('belt','deck_sha256','max_hp','floor'))
        base=raw_digest(e);f=step(s,f,110)
        assert stable(e,f)==after and raw_digest(e)==base and f.state.vector[6]==5
        result.append(dict(action=code,before=before,after=after,exit_controls=legal(f),cloned_observation=base))
    return result


def camp_and_ooze(seed,actions):
    rows=[]
    for mode,path in [('rest',(110,)),('recall',(112,)),('smith',(111,110,172))]:
        e,s,f=position(seed,actions[:91]);previous=stable(e,f);v=f.state.vector
        changes=[]
        for a in path:
            f=step(s,f,a);changes.append(dict(action=a,page=f.page,controls=legal(f)))
        expected='PERMANENT_CARD_LEAVE' if mode=='smith' else 'REST_PROCEED'
        assert f.page==expected and legal(f)==[70,105,171]
        data=stable(e,f)
        if mode=='rest':assert data['hp']==min(previous['max_hp'],previous['hp']+int(previous['max_hp']*.3))
        if mode=='smith':
            changes_to_deck=[(a,b) for a,b in zip(effects.deck(v),effects.deck(f.state.vector)) if a!=b]
            assert len(changes_to_deck)==1 and changes_to_deck[0][0][0]==changes_to_deck[0][1][0] and changes_to_deck[0][0][1]+1==changes_to_deck[0][1][1]
        if mode=='recall':
            probe=f.state.vector
            assert v[12:15]==(0,0,0) and probe[12:15]==(1,0,0)
            assert data['hp']==previous['hp'] and data['deck_sha256']==previous['deck_sha256']
        base=raw_digest(e);f=step(s,f,171)
        assert f.state.vector[6]==5 and raw_digest(e)==base and stable(e,f)==data
        rows.append(dict(branch=mode,actions=changes,before=previous,after=data,raw_after=base))
    e,s,f=position(seed,actions[:94]);original=stable(e,f);first=step(s,f,110)
    assert first.state.vector[0]==61 and legal(first)==[70,105,110,111]
    second=step(s,first,110);now=stable(e,second)
    assert second.page=='OOZE_LEAVE' and legal(second)==[70,105,110] and now['hp']==55
    assert now['gold']==original['gold'] and now['relics']==original['relics']+['THE_BOOT']
    raw=raw_digest(e);f=step(s,second,110)
    assert raw_digest(e)==raw and f.state.vector[6]==5
    rows.append(dict(branch='reach_twice',before=original,after=now,steps=[110,110,110],raw_after=raw))
    return rows


def run():
    journal,actions,seed=read();original=[];cases=[]
    for n,(page,proceed) in PHASES.items():
        native=native_label(journal[n]['before']['raw'])
        assert native['potions'][0]=={'id':'EntropicBrew','drink':True,'drop':True}
        assert native['potions'][1]=={'id':'Potion Slot','drink':False,'drop':False}
        for a in (70,105,proceed):
            proof=branch(page,proceed,a,seed,actions[:n])
            assert all(proof['before'][k]==native[k] for k in ('hp','max_hp','gold','floor'))
            cases.append(proof)
        original.append(dict(before_command=n+1,raw_hash=journal[n]['before']['raw_hash'],state=native))
    rules=campaign.read(HERE/'RULES.json')
    result=dict(edition=edition.__name__,adapter_sha256=campaign.sha(HERE/'session.py'),
                original_inputs=len(journal),journal_sha256=campaign.sha(JOURNAL),original=original,interlude_actions=cases,
                face_choices=material(seed,actions,rules),alternate_room_choices=camp_and_ooze(seed,actions))
    campaign.write(HERE/'BRANCHES.json',result)
    print(len(cases),len(result['face_choices']),len(result['alternate_room_choices']))
if __name__=='__main__':run()
