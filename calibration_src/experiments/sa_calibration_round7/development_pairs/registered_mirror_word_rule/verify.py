"""Verify all predicted merchant phrases, the independent gap recorder and complete card acquisition."""
from hashlib import sha256
from zipfile import ZipFile
import json
from . import matrix,stream
from ..registered_mirror_presentation import verify as old
from ...background_native import offscreen_probe

def run():
    files=matrix.files;read=old.checks.read
    jar=offscreen_probe.R6/'game/desktop-1.0.jar'
    assert offscreen_probe.digest(jar)==old.checks.RETAIL
    with ZipFile(jar) as archive:
        data=archive.read('localization/eng/characters.json')
    phrases=json.loads(data.decode('utf-8-sig'))['Shop Screen']['NAMES'][7:12]
    assert [p.split()[0][0] for p in phrases]==['~','A','@','N','H']
    cases=files.read(matrix.HERE/'INPUTS.json')
    assert cases==matrix.generate()
    rows=[]
    for spec in cases:
        group=matrix.HERE/f"message_{spec['message']}"
        for rep in (1,2):
            path=group/f'TRACE_4101_0_1_{rep}.json.gz';doc=read(path)
            p,g,m=doc['purchase'],doc['gap'],doc['mirror']
            assert doc['source']==old.checks.RETAIL and doc['status']=='settled' and m['disabled_effects'] and m['fast_mode']
            phrase,rand=stream.payment(spec['initial'],m['deck_before'],p['pitch'])
            assert phrase==spec['message'] and rand.state()[:2]==tuple(spec['post_payment'])==tuple(map(int,g['before']))
            assert g['before']==p['after'] and list(map(int,p['before']))==spec['initial']
            assert doc['speech']==dict(text=phrases[phrase],language='ENG',character_split=False)
            assert len(g['calls'])==stream.GAP_CALLS[phrase]
            site={0:'<init>',2:'applyEffects'}.get(phrase)
            for stack in g['calls']:
                assert 'com.megacrit.cardcrawl.ui.SpeechWord.'+site in stack and 'com.megacrit.cardcrawl.shop.ShopScreen.updateSpeech' in stack
            trial=stream.unbounded(phrase,rand.state()[:2],False);assert trial
            at,end=trial
            assert tuple(map(int,g['after']))==tuple(map(int,m['before']))==at[:2]
            assert tuple(map(int,m['acquired']))==end[:2] and end[-1]-at[-1]==len(m['stack_trace'])==604
            r,z=doc['rows'][2:4];chosen=r['shop']['cards'][0]
            assert chosen['uuid']==m['uid'] and z['deck'][:-1]==r['deck'] and z['deck'][-1][:2]==[chosen['id'],chosen['upgrades']]
            rows.append(dict(message=phrase,repeat=rep,native=files.sha(path),gap=at[2],copy=end[2]-at[2],end=list(end[:2])))
    natural=[]
    for i,pick in old.CASES.items():
        source=matrix.original.HERE/f'MODEL_{i}.json';model=files.read(source)
        assert len(model['clone_deck'])==len(model['copies'])
        for rep in (1,2):
            p=old.HERE/'continuous'/f'TRACE_{i}_{pick}_1_{rep}.json.gz';d=read(p)
            x,y=d['rows'][2:4];m=d['mirror'];pay=d['purchase'];selected=model['copies'][pick]
            assert pay['gold_after']==model['after_gold']==x['gold']==selected['gold']
            phrase,q=stream.payment(model['natural_words'],len(model['clone_deck']),model['pitch'])
            assert list(q.state()[:2])==list(map(int,pay['after']))==model['after_payment'][1:]
            result=stream.unbounded(phrase,q.state()[:2],y['max_hp']>x['max_hp']);assert result
            a,b=result;assert a[:2]==tuple(map(int,m['before'])) and b[:2]==tuple(map(int,m['acquired']))
            assert y['deck'][:-1]==x['deck'] and y['deck'][-1][:2]==[selected['card'],selected['new'][1]]
            assert (y['hp'],y['max_hp'])==(selected['hp'],selected['maximum'])
            natural.append(dict(index=i,repeat=rep,message=phrase,gap=a[2],copy=b[2]-a[2],original=files.sha(p),model=files.sha(source)))
    files.write(matrix.HERE/'VERIFIED.json',dict(game=old.checks.RETAIL,english_source=sha256(data).hexdigest(),controls=rows,
             separate_registered=natural,settings=dict(language='ENG',fast_mode=True,disable_effects=True),
             physical_choices=sum(len(files.read(matrix.original.HERE/f'MODEL_{i}.json')['copies']) for i in old.CASES)))
    print(len(rows),len(natural),[x['gap'] for x in rows[::2]],flush=True)
if __name__=='__main__':run()
