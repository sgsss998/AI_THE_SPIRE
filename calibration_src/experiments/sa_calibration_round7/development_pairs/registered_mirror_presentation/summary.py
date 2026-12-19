"""Audit card identity, relic reactions and the full stream from payment to acquisition."""
from . import verify

def run():
    root=verify.HERE
    files=verify.original.source.files
    visual=files.read(root/'VISUAL_CONTROL.json')
    assert visual['game']==verify.checks.RETAIL and visual['copies']==visual['independent_courier_purchases']==16
    additions=[]
    for stream in ('shared','registered'):
        for i,pick in ((4101,1),(4101,5),(4948,1),(4948,0)):
            path=root/stream/f'TRACE_{i}_{pick}_1_1.json.gz'
            d=verify.checks.read(path)
            before,after=d['rows'][2:4]; card=before['shop']['cards'][pick]; m=d['mirror']
            source=files.read(verify.positions.HERE/f'POSITION_{i}.json')
            words=verify.mirror_trace.WORDS if stream=='shared' else source['job']['process_rng']['initial_words']
            assert d['status']=='settled' and d['source']==visual['game']
            assert m['before']==list(map(str,words)) and m['disabled_effects'] and m['fast_mode'] and m['gain_frame']==30
            assert card['uuid']==m['uid'] and card['id']==m['card']
            assert after['deck'][:-1]==before['deck'] and after['deck'][-1][2] not in {c[2] for c in before['deck']}
            assert after['deck'][-1][:2]==[card['id'],1 if i==4101 else card['upgrades']]
            hp=6 if i==4948 and card['id']=='AscendersBane' else 0
            assert [after[k]-before[k] for k in ('hp','max_hp')]==[hp,hp]
            calls=verify.calls(m['before'],m['acquired'])
            assert calls==len(m['stack_trace'])==(734 if hp else 604)
            additions.append(dict(case=i,pick=pick,stream=stream,card=card['id'],old_upgrade=card['upgrades'],
                     new_upgrade=after['deck'][-1][1],hp_gain=hp,calls=calls,original=files.sha(path)))
    payments={}
    for i,pick in verify.CASES.items():
        pair=[]
        for repeat in (1,2):
            path=root/'continuous'/f'TRACE_{i}_{pick}_1_{repeat}.json.gz'
            doc=verify.checks.read(path)
            p,m=doc['purchase'],doc['mirror']
            a,b=doc['rows'][2:4]; card=a['shop']['cards'][pick]
            origin=verify.positions.HERE/f'POSITION_{i}.json'
            assert files.sha(origin)==doc['position'] and doc['status']=='settled' and doc['source']==visual['game']
            assert p['before']==list(map(str,files.read(origin)['job']['process_rng']['initial_words']))
            assert p['gold_before']-p['price']==p['gold_after']==a['gold']==b['gold']
            assert p['misc_before']==p['misc_after'] and m['disabled_effects'] and m['fast_mode']
            assert card['uuid']==m['uid'] and card['id']==m['card']==b['deck'][-1][0]
            assert a['deck']==b['deck'][:-1] and b['deck'][-1][2] not in {c[2] for c in a['deck']}
            paid=verify.calls(p['before'],p['after']);gap=verify.calls(p['after'],m['before']);gain=verify.calls(m['before'],m['acquired'])
            assert paid==len(a['deck'])+4+int(p['pitch']) and gap is not None
            assert gain==len(m['stack_trace'])==(734 if i==4948 else 604)
            pair.append(dict(repeat=repeat,price=p['price'],deck=len(a['deck']),payment_calls=paid,between_calls=gap,
                         gain_calls=gain,out=m['acquired'],original=files.sha(path)))
        assert {k:v for k,v in pair[0].items() if k not in ('repeat','original')}=={k:v for k,v in pair[1].items() if k not in ('repeat','original')}
        payments[i]=pair
    files.write(root/'ACQUISITIONS.json',dict(game=visual['game'],visual_control=files.sha(root/'VISUAL_CONTROL.json'),
                   alternative_selections=additions,continuous_purchases=payments))
    paths=sorted([*root.glob('*.py'),*root.glob('*.json.gz'),*root.glob('*/*.json.gz'),
                  root/'REPORT.md',root/'ACQUISITIONS.json',root/'VISUAL_CONTROL.json'])
    files.write(root/'FILES.json',{str(p.relative_to(root)):files.sha(p) for p in paths})
    print(len(paths),[(i,w[0]['between_calls']) for i,w in payments.items()],flush=True)

if __name__=='__main__':run()
