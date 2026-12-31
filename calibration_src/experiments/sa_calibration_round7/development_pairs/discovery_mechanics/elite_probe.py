"""Fork the exact failing run before each available claim to locate the first changed row."""
import json
from . import survey
from ... import campaign
from ...event_results import session as game

def run():
    initial=campaign.read(survey.HERE/'976.json')
    job=initial['job']
    rows=[]
    for aid in initial['legal']:
        stream=job['process_rng']
        e=survey.current.make_engine(process_words=stream['initial_words'],purchase_sound=stream['shop_pitch'])
        s=survey.current.make_session(e)
        f=s.reset(job['seed'])
        for a in initial['actions']:
            f=survey.step(s,f,a)
        owner=e._inner.delegate._reward
        op,slot=owner.choices[aid]
        def read():
            p=owner.provider.peek()
            raw=owner.provider.backend._current
            return dict(hp=p.base[:3],step=p.step_count,area=p.base[5:10],relics=game.relics(p.base),
                        rows=[dict(row=p.base[322+6*i:328+6*i],mask=p.mask146[81+i],name=m['kind_name'],
                                   physical_slot=m['source_ref']['public_slot'],described=m['described'])
                              for i,m in enumerate(raw.choice_metadata['choices'])])
        before=read()
        try:
            dest=survey.step(s,f,aid)
            error=None
            dest_page=dest.page
        except Exception as exc:
            error=f'{type(exc).__name__}: {exc}'
            dest_page=None
        after=read()
        rows.append(dict(a=aid,operation=op,slot=slot,before=before,after=after,error=error,page=dest_page))
        print(aid,op,slot,error,dest_page,[(x['row'],x['mask']) for x in after['rows']],flush=True)
    campaign.write(survey.HERE/'ELITE_MENU.json',rows)
if __name__=='__main__':
    run()
