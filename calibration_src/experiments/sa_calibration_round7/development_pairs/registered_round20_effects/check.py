"""Verify draw inhibition by actually drawing and isolate the spores from the lethal poison."""
from copy import deepcopy
from . import native
from ..registered_looter_terminal.audit import RETAIL,read_packed

def verify_draw(mod,obs,journal):
    assert obs['source']==RETAIL and obs['status']=='settled' and obs['journal']==journal and obs['prefix']==24
    begin,held,clear,draw=obs['phases'];assert [r['phase'] for r in (begin,held,clear,draw)]==['before_draw','after_blocked_draw','without_power','after_real_draw']
    skip=('phase','tick')
    stable=lambda q:{k:v for k,v in q.items() if k not in skip}
    assert stable(begin)==stable(held)
    controlled=deepcopy(held);del controlled['powers']['No Draw'];assert stable(clear)==stable(controlled)
    assert begin['powers']=={'No Draw':-1} and clear['powers']=={} and draw['powers']=={}
    assert draw['hand']==clear['hand']+[clear['draw'][-1]] and draw['draw']==clear['draw'][:-1]
    for key in ('hp','block','energy','discard','exhaust','ai','card','shuffle','actors'):assert draw[key]==begin[key]
    off,on=mod['no_draw'];assert off['removed'] is False and on['removed'] is True and off['before']==on['before']==off['after']
    old=on['before'];new=on['after']
    assert old['no_draw']==1 and new['no_draw']==0 and new['hand']==old['hand']+[old['draw'][-1]] and new['draw']==old['draw'][:-1]
    names=mod['names']
    assert len({card[0] for key in ('hand','draw','discard','exhaust') for card in begin[key]})==sum(len(begin[k]) for k in ('hand','draw','discard','exhaust'))
    for real,sim in ((begin,old),(draw,new)):
        for k in ('hand','draw','discard'):
            assert [x[1:] for x in real[k]]==[[names[str(q[0])],q[4]] for q in sim[k]]
        assert [real[k] for k in ('hp','block','energy')]==[sim[k] for k in ('hp','block','energy')]
        assert all(list(map(int,real[k]))==sim[k] for k in ('ai','card','shuffle'))
    return dict(blocked=True,same_top_card_drawn_when_cleared=True,original_uuid=clear['draw'][-1][0],physical_id=old['draw'][-1][1],
              card=clear['draw'][-1][1],hand_amounts=[len(z['hand']) for z in (begin,held,clear,draw)],original_marker=-1,model_marker=1)

def verify_spores(model,retail,journal):
    fixed,control=retail;mod,altered=model['spores'];assert not mod['removed'] and altered['removed']
    for i,(raw,scenario) in enumerate(zip(retail,(mod,altered))):
        assert raw['source']==RETAIL and raw['prefix']==126 and raw['journal']==journal and raw['status']=='settled'
        a,b,c=raw['phases'];assert [z['phase'] for z in (a,b,c)]==['before','fixed','settled']
        x=deepcopy(a);x.pop('phase');x.pop('tick');y=deepcopy(b);y.pop('phase');y.pop('tick')
        if i:del x['actors'][1]['powers']['Spore Cloud']
        assert x==y
        assert len({m['identity'] for m in a['actors']})==3 and [m['identity'] for m in a['actors']]==[m['identity'] for m in c['actors']]
        assert [m['hp'] for m in a['actors']]==[0,1,27] and [m['hp'] for m in c['actors']]==[0,0,27]
        assert a['actors'][1]['powers']['Poison']==2 and a['actors'][1]['powers']['Spore Cloud']==2
        assert c['actors'][1]['powers']=={} and c['actors'][2]['powers']=={'Spore Cloud':2,'Strength':15}
        assert c['powers'].get('Vulnerable',0)==scenario['after']['vulnerable']==(0 if i else 2)
        assert c['hp']==scenario['after']['hp']==8 and c['energy']==scenario['after']['energy']
        for k in ('ai','card','shuffle'):assert list(map(int,c[k]))==scenario['after'][k]
    assert not any(model['public'][1]['powers']) and model['public'][1]['hp']==0
    return dict(victim=1,poison_before=2,hp_before=1,additional_vulnerable=2,control_vulnerable=0,alive_fungus_strength=15,
                health_both=8,physical_target=fixed['phases'][0]['actors'][1]['identity'])

def run():
    from . import candidate,review
    h=native.HERE;db=native.previous.campaign.files;sig=candidate.interface_signature().state_sha256
    p=h/'originals/20.json.gz';now=read_packed(p);base=h.parent/'registered_combat_and_merchant_gifts/originals/20.json.gz';old=read_packed(base)
    model=db.read(h/'MODEL.json');assert model['signature']==sig==now['signature']['state_sha256'] and model['replay']==db.sha(p)
    assert model['journal']==now['journal_sha256']==old['journal_sha256']==db.sha(native.archive(20)/'ACTIONS.jsonl')
    assert now['naturally_replayed'] and old['checked_original_inputs']==now['checked_original_inputs']==now['original_inputs']==131 and now['field_group_checks']==2491
    assert now['timer_mismatches']==0 and [(z['index'],z['phase']) for z in old['raw_exact_differences'][-2:]]==[(127,'after'),(128,'before')]
    assert old['raw_exact_differences'][:-2]==now['raw_exact_differences'] and len(now['raw_exact_differences'])==4
    evidence={k:read_packed(h/f'RETAIL_{k}.json.gz') for k in ('draw','spores','remove_spores')}
    draw=verify_draw(model,evidence['draw'],model['journal'])
    fungus=verify_spores(model,[evidence[x] for x in ('spores','remove_spores')],model['journal'])
    judged=review.review(now,native.archive(20),draw);assert not judged['passing_in_measured_scope'] and len(judged['verified'])==4
    assert [(q['index'],q['kind'],[e['retail_action'] for e in q['evidence']]) for q in judged['remaining']]==[(98,'missing',[70])]
    db.write(h/'REVIEWED.json',judged)
    finish,=now['terminal_pairs'];assert finish['native']==finish['model']==dict(hp=0,max_hp=71,gold=146,floor=7,act=1,won=False)
    import tarfile,json
    archive=h.parent/'registered_emerald_comparison/ORIGINAL_RANDOM20.tar.gz'
    with tarfile.open(archive) as pack:
        seed=json.load(pack.extractfile('SEED.json'));assert seed['seed_argument'] is None and seed['seed']==-2796300762975812734 and seed['seed']%(1<<64)==now['seed']
    route_file=h/'routes'/sig/'0939.json';regression=db.read(route_file)
    assert regression['old']==regression['same_prefix']==286 and regression['actions']==289 and regression['floor']==13
    assert regression['gaps']==['death_boundary_unknown'] and regression['semantic'] is None
    trace_file=route_file.with_suffix('.json.gz')
    assert db.sha(trace_file)==regression['route']
    db.write(h/'AUDIT.json',dict(signature=sig,original_seed=seed['seed'],unsigned_encoding=now['seed'],original_inputs=131,
        development_case_939=dict(old_inputs=286,matching_inputs=286,new_inputs=289,next_stop=regression['gaps'],trace=regression['route']),
        field_group_checks=2491,raw_state_remaining=4,raw_action_rights_remaining=1,unexplained=1,remaining=judged['remaining'],source=db.sha(archive),full=db.sha(p),reviewed=db.sha(h/'REVIEWED.json'),model=db.sha(h/'MODEL.json'),
        primary={n:db.sha(h/f'RETAIL_{n}.json.gz') for n in evidence},no_draw=draw,causal_spores=fungus,terminal=finish))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,131,2491,len(judged['verified']),flush=True)
if __name__=='__main__':run()
