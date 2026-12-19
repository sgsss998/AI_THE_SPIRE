"""Compare the full nested-offer branching points, both RNG words, counters, hands and menus."""
from .sample import HERE
from experiments.sa_calibration_round6.reference import read,write
def key_rng(native):
    ui=native['compact']['screen'];belt=native['compact']['belt']
    valid=[]
    for line in native['rng']:
        fields=line.split('\t')
        if fields[0]==ui and fields[4:]==belt:
            valid.append(tuple(map(int,fields[1:4])))
    assert valid,(ui,belt,native['rng'])
    return list(valid[-1])
def legal(native):
    view=native['compact'];screen=native['screen']
    if view['screen']!='CARD_REWARD':return None
    result=set(range(110,110+len(screen['cards'])))
    if screen['skip_available']:result.add(177)
    for j,p in enumerate(native['potions']):
        if p['can_discard']:result.add(105+j)
        if p['can_use']:
            assert not p['requires_target']
            result.add(70+j)
    return sorted(result)
def result():
    from .sample import baseline
    from silent_env.observation import schema
    sentry=schema()['enums']['MonsterId']['SENTRY']+1
    names=baseline.make_engine()._source._backend.CARD_IDS
    sims=read(HERE/'SIMULATOR.json');cases=[]
    for name,a,second in [('drink',70,111),('discard',105,None)]:
        data=read(HERE/('ORIGINAL_'+name+'.json'))
        source=next(x['history'] for x in sims if x['case']==[a,0,second]);states=[]
        assert len(data['timeline'])==138 and data['status']=='settled'
        for idx,(native,sim) in enumerate(zip(data['receipts'],source,strict=True)):
            n=native['compact'];real_cards=[k[0] for k in n['cards']];observed=legal(native);rng=key_rng(native)
            checks={'offer_order':sim['faces']==real_cards,'rng_words_and_counter':sim['rng']==rng,'hp':sim['hp']==n['hp'],
                    'physical_potion_slots':list(sim['belt'][:len(n['belt'])])==[{'Potion Slot':0,'PowerPotion':35}[item] for item in n['belt']] and not any(sim['belt'][len(n['belt']):]),
                    'player_hp_max_gold_block_energy':sim['resources']==[n[k] for k in ('hp','max','gold','block','energy')],
                    'enemy_slots_hp_block':sim['enemies']==[[sentry,hp,block] for uid,hp,block in n['enemies'] if uid=='Sentry'] and len(sim['enemies'])==len(n['enemies']),
                    'current_hand_costs':[c[4] for c in sim['hand']]==[c[2] for c in native['instances']],
                    'hand_names':True}
            model_hand=[names[c[0]-1] for c in sim['hand']];native_hand=[c[0] for c in native['instances']]
            checks['hand_names']=model_hand==native_hand
            if observed is not None:checks['legal_card_and_potion_controls']=sim['actions']==observed
            states.append(dict(index=idx,checks=checks,original_rng=rng,simulator_rng=sim['rng'],original_menu=observed,simulator_menu=sim['actions'],
                               original_offer=real_cards,simulator_offer=sim['faces'],original_hand=native_hand,simulator_hand=model_hand,
                               original_hand_costs=[c[2] for c in native['instances']],simulator_hand_costs=[c[4] for c in sim['hand']]))
        cases.append(dict(branch=name,retail_prefix=138,states=states))
    issues=[(c['branch'],s['index'],k) for c in cases for s in c['states'] for k,v in s['checks'].items() if not v]
    return dict(cases=cases,first_problem=issues[0] if issues else None,issues=issues)
if __name__=='__main__':write(HERE/'PAIRED.json',result())
