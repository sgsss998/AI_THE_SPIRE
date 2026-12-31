import sys
from . import survey
from ..following_combat.capture import replay,step
from ..following_combat.session import decision_pages
from ...wall.verify import legal

def inspect(i):
    s=survey;case=s.campaign.read(s.HERE/'cases'/f'{i}.json')
    job=case['job'];cfg=job['process_rng'];e=s.v76.make_engine(process_words=cfg['initial_words'],purchase_sound=cfg['shop_pitch'])
    public=s.v76.make_session(e);p=decision_pages(public);snap=[];prev=p._publish
    old=public.reset(job['seed'])
    for a in case['prefix'][:-1]:old=step(public,old,a)
    def capture(f):
        result=prev(f)
        raw=e._raw;sel=raw.choice_metadata['selection'];metadata=raw.choice_metadata['choices']
        snap.append(dict(source_page=f.page,complete=f.policy_mask==f.supported_actions,gaps=f.action_gaps,src_legal=legal(f),
            out_page=result.page,out_gaps=result.action_gaps,out_legal=legal(result),
            raw_inputs=[i for i,on in enumerate(raw.backend_mask) if on],bindings=[(b.policy_id,b.simulator_id,b.operation,b.choice_row) for b in raw.bindings],
            selection=dict(sel),hando=repr(raw.hand_order),choices=[dict(kind=d['kind_name'],sim=d['sim_action'],row=d['slot'],name=dict(d['card_identity']) if d.get('card_identity') else None,parameters=d.get('parameters'))for d in metadata],menus={k:str(v)[:180] for k,v in vars(e).items() if ('hand' in k or 'menu'in k) and v is not None},v=f.state.vector[26:29]))
        return result
    p._publish=capture
    f=step(public,old,case['prefix'][-1]);snap[-1]['outer']=dict(page=f.page,legal=legal(f),gaps=f.action_gaps)
    survey.campaign.write(s.HERE/f'MENU-{i}.json',snap)
    print(i,case['prefix'][-1],[(r['source_page'],r['selection']['task_name'],r['src_legal'],r['bindings'],r['menus'])for r in snap],flush=True)
if __name__=='__main__':
    if not sys.argv[1:]:
        from concurrent.futures import ProcessPoolExecutor
        ids=[int(f.stem) for f in (survey.HERE/'cases').glob('*.json') if survey.campaign.read(f)['frames'][-1]['after']['rows']['input']==2]
        with ProcessPoolExecutor(2) as p:list(p.map(inspect,ids))
    else:
        for x in sys.argv[1:]:inspect(int(x))
