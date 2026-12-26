"""Check original reward generation, every offered input, permanent card instance and settlement."""
import gzip
import hashlib
import json
import sys
from functools import lru_cache
from zipfile import ZipFile
from ...background_native.offscreen_probe import R6
from ..bowl_doll_followups import paired as states
from ..mushroom_statue_loot import original as original_fixture
from . import candidate,source
from .source import HERE,files


@lru_cache
def retail_card_names():
    with ZipFile(R6/'game/desktop-1.0.jar') as jar:
        raw=json.loads(jar.read('localization/eng/cards.json').decode('utf-8-sig'))
    return {card:value['NAME'] for card,value in raw.items() if 'NAME' in value}


def check(idx,branch):
    path=HERE/f'RETAIL_{idx}_{branch}.json.gz';data=json.load(gzip.open(path,'rt'))
    src=HERE/f'SOURCE_{idx}.json';case=files.read(src)
    assert data['status']=='settled' and data['source']==states.RETAIL and data['seed']==case['job']['seed']
    assert data['source_position']==files.sha(src) and data['peer']==files.sha(original_fixture.HERE/'peer.py')
    template=(original_fixture.HERE/'MushroomFight.java').read_text()
    code=template[:template.index('            player.relics.clear();')]+(HERE/'Inventory.inc').read_text()+template[template.index('            AbstractDungeon.overlayMenu.proceedButton.hide();'):]
    assert data['fixture_sources']=={'MushroomFight.java':hashlib.sha256(code.encode()).hexdigest()}
    events=data['event']
    assert [x.get('options') for x in events[:2]]==[['stomp','eat'],['fight']]
    assert [x['cmd'] for x in events[:2]]==['choose 0','choose 0']
    assert len(events)==3 and events[2]['enemies']==['FungiBeast']*3 and events[2]['cmd'].startswith('play ')
    for key,expected in case['reward_after'].items():
        actual=data['generated'][key]
        assert (list(map(int,actual)) if isinstance(actual,list) else actual)==expected,(idx,key,actual,expected)
    engine,session,f=source.replay(candidate,case['job'],case['prefix'])
    assert f.page=='COMBAT_REWARD' and not f.action_gaps
    errors={n['at']:n['error'] for n in data['errors']};log=[]
    rows=data['rows']
    for j,row in enumerate(rows):
        cmd=row.get('cmd','').split();name=row.get('label')
        actual=states.retail(row)
        if j:actual.pop('keys')  # the fixture reads flags once, at original reward generation
        public=states.model(engine,f)
        if public['screen']=='CARD_REWARD':
            assert public['options']==[states.norm(key)+'+'*n for key,n in public['cards']]
            public['options']=[states.norm(retail_card_names()[key])+'+'*n for key,n in public['cards']]
        try:states.compare(public,actual)
        except ValueError as ex:raise ValueError((idx,branch,j,name,*ex.args)) from ex
        if j:
            old=rows[j-1];prior=old['deck']
            assert row['deck'][:len(prior)]==prior
            selected=old['label'].startswith('take')
            assert len(row['deck'])==len(prior)+int(selected)
            if selected:assert row['deck'][-1]==old['cards'][int(old['cmd'].split()[1])]
        a=None
        if cmd:
            if cmd[0]=='choose':a=public['controls'][int(cmd[1])]
            elif cmd[0]=='proceed':a=171
            elif cmd[0]=='skip':a=177
            elif cmd[:2]==['potion','discard']:a=105+int(cmd[2])
            elif cmd[:2]==['potion','use']:
                assert 'cannot be used' in errors.pop(j).lower() and not f.supported_actions[70+int(cmd[2])]
            else:raise ValueError(cmd)
        if a is not None:
            before=f;f=source.step(session,f,a)
            assert not candidate.checks.audit_frame(f) and not candidate.checks.audit_transition(before,a,f)
        log.append(dict(label=name,action=a,screen=public['screen'],fields=list(actual),gold=public['stats'][2]))
    assert not errors and rows[-1]['screen']=='MAP' and log[-1]['screen']=='MAP'
    return dict(index=idx,branch=branch,source_sha=files.sha(path),matched_rng=case['reward_after'],positions=log)


if __name__=='__main__':
    jobs=[(i,'claim') for i in source.indices()]+[(i,'potion') for i in (4372,8335,8513,9963)]+[(8670,'sozu'),(8670,'alternate'),(9963,'alternate'),(2975,'skip')]
    if sys.argv[1:]:jobs=[(int(i),b) for i,b in (a.split(':') for a in sys.argv[1:])]
    result=[]
    for idx,branch in jobs:
        report=check(idx,branch);result.append(report)
        print(idx,branch,len(report['positions']),flush=True)
    if not sys.argv[1:]:
        files.write(HERE/'PAIRED.json',dict(signature=candidate.interface_signature().state_sha256,branches=result,
                    states=sum(len(r['positions']) for r in result)))
