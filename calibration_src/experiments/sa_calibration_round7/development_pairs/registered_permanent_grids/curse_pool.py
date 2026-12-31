"""Exercise every original curse exclusion and every remaining draw position."""
from pathlib import Path
from tempfile import TemporaryDirectory

from ...death_family.thief_rewards.observation.build import build
from ...grids.original import transformations
from . import astro_session, capture, kernel

def run():
    cfg=capture.campaign.read(capture.HERE/'ASTRO_POSITION.json')
    case=capture.campaign.read(capture.HERE/'CASE_1178.json')
    engine=capture.edition.make_engine()
    names=list(engine._source._backend.CARD_IDS)
    curses=astro_session.CURSES
    bound=len(curses)-1
    states={}
    stream=astro_session.Sequence(cfg['rng'])
    while len(states)<bound:
        state=stream.state()
        index=astro_session.Sequence(state).integer(bound)
        states.setdefault(index,state)
        stream.integer(101)
        assert stream.calls<2000
    cases=[]
    for excluded in curses:
        for index in range(bound):
            a,b,n=states[index]
            cases.append(dict(seed=case['job']['seed'],floor=int(cfg['stats'][3]),rng=[n,a,b],chosen=excluded,color='curse'))
    original=transformations(cases)
    with TemporaryDirectory() as tmp:
        cpp=Path(tmp)/'curse_pool.cpp'
        cpp.write_text(kernel.source_text()+'\n'+(capture.HERE/cpp.name).read_text())
        native=build(tmp,cpp,'_r7_astrolabe_curse_pool')
    rows=[]
    for case,card in zip(cases,original,strict=True):
        n,a,b=case['rng']
        excluded=case['chosen']
        expected,end=astro_session.expected([excluded],(a,b,n))
        native_id,*native_rng=native.transform(names.index(excluded),a,b,n)
        assert card==expected[0][0]==names[native_id] and card!=excluded and tuple(native_rng)==end
        rows.append(dict(excluded=excluded,index=astro_session.Sequence((a,b,n)).integer(bound),
                         original=card,native=names[native_id],start=[a,b,n],end=native_rng))
    assert all(len({row['original'] for row in rows if row['excluded']==c})==bound for c in curses)
    capture.campaign.write(capture.HERE/'CURSE_POOL.json',dict(originals=len(curses),pairs=len(rows),rows=rows))
    print(len(curses),len(rows),flush=True)

if __name__=='__main__':run()
