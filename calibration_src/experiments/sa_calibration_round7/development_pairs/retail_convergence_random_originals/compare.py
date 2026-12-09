"""Replay independent blank-seed source captures on the registered S3657/A224 deployment."""
from contextvars import ContextVar
from dataclasses import replace
from functools import lru_cache
import json
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_retail_convergence import edition, geometry
from ..combined_combat import native_compare as legacy
from ..fresh_shop_bandits import compare as tenth
from ..hexaghost_burn.compare import compose

EXPECTED='8a1e35f74673a90f29ca85a16b05cbc82cc519eb05c5e9c3d5a0a8de24039b5f'
extra=ContextVar('original_per_enemy_countdowns',default=None)
final_pair=ContextVar('last_two_source_boundaries',default=frozenset())

@lru_cache(maxsize=1)
def registered():
    sig=edition.interface_signature();parent=edition.calibrated.interface_signature()
    suffix=edition.darkling.TAG+edition.timer.TAG+edition.corpses.TAG
    if sig.state_sha256!=EXPECTED or sig.state_version!=parent.state_version+suffix or (sig.observation_dimension,sig.actions)!=(3657,224):
        raise ValueError('Not the registered convergence interface')
    return sig,parent


def base(frame):
    sig,parent=registered()
    if frame.state.state_version!=sig.state_version or len(frame.state.vector)!=3657 or len(frame.supported_actions)!=224:
        raise ValueError('Unexpected actual state at a native decision')
    return replace(frame, state=replace(frame.state,vector=frame.state.vector[:3652],state_version=parent.state_version))


def build(checks_for_tenth):
    def original_action(row,f,e):return legacy.original_action(row,base(f),e)
    def inspect(f,e,row):return legacy.inspect(base(f),e,row)
    def model_to_original(a,row,f,e):return legacy.model_to_original(a,row,base(f),e)
    def decoded(g,f,e):
        n,m=legacy.decoded(g,base(f),e)
        if 'all_living_monster_powers' in m and any(
                actor['id']=='Exploder' and actor['current_hp']>0 and not actor.get('is_gone')
                for actor in g['combat_state']['monsters']):
            actors=[(i,actor) for i,actor in enumerate(g['combat_state']['monsters']) if actor['current_hp']>0 and not actor.get('is_gone')]
            for (i,actor),powers in zip(actors,m['all_living_monster_powers'],strict=True):
                if actor['id']=='Exploder':powers['explosive']=int(f.state.vector[3652+i])
        return n,m
    def comparator(sig):
        actual,parent=registered()
        if sig!=actual.metadata():raise ValueError('Wrong signed interface passed to comparator')
        prev=legacy.comparator(parent.metadata())
        def check(e,f,snap):
            differences=dict(prev(e,base(f),snap));g=snap['raw']['game_state'];cb=g.get('combat_state',{})
            values=[0]*5
            if cb and f.state.vector[7] and not f.done:
                for i,m in enumerate(cb['monsters']):
                    if m['id']=='Exploder' and m['current_hp']>0 and not m['is_gone']:
                        sources=[p['amount'] for p in m['powers'] if p['id']=='Explosive'];assert len(sources)==1
                        if i>=5:raise ValueError('Unknown original Exploder entity index')
                        values[i]=sources[0]
            native_timer=list(map(int,f.state.vector[3652:]));token=(snap['session'],snap['sequence']);extra.get()[token]={'original':values,'simulator':native_timer}
            if token in final_pair.get():
                mask=[i for i,allowed in enumerate(f.supported_actions) if allowed]
                extra.get()[token]['public']={
                    'done':bool(f.done),'legal_actions':mask,'hp':int(f.state.vector[0]),
                    'max_hp':int(f.state.vector[1]),'gold':int(f.state.vector[2]),
                    'floor':int(f.state.vector[3]),'act':int(f.state.vector[4]),
                    'original_screen':g['screen_type'],'original_commands':snap['raw']['available_commands'],
                    'whole_comparator_differences':dict(differences)}
            if g['screen_type']=='GAME_OVER' and f.done:
                extra.get()[token]['terminal']={'native':dict(hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],floor=g['floor'],act=g['act'],won=bool(g['screen_state']['victory'])),
                                              'model':dict(hp=int(f.state.vector[0]),max_hp=int(f.state.vector[1]),gold=int(f.state.vector[2]),floor=int(f.state.vector[3]),act=int(f.state.vector[4]),won=bool(e._source._env.won))}
            if values!=native_timer:differences['explicit_original_exploder_timers']={'original':values,'model':native_timer}
            return differences
        return check
    def smoke_frame(f):return legacy.cards.smoke_frame(base(f))
    wait=bind(legacy.cards.prior.old.replay.natural_wait,smoke_frame=smoke_frame)
    replay=bind(legacy.cards.prior.old.replay.retail_replay,geometry=geometry,natural_wait=wait)
    methods=SimpleNamespace(**dict(vars(legacy.methods),decoded=decoded,make_comparator=comparator,original_action=original_action,
            inspect=inspect,model_to_original=model_to_original,wall=SimpleNamespace(retail_replay=replay)))
    paired=tenth.paired if checks_for_tenth else legacy.gremlins.paired_run
    broader=bind(legacy.broader,geometry=geometry,methods=methods,paired=SimpleNamespace(run=paired))
    raw=bind(legacy.raw,geometry=geometry,broader=broader)
    source=SimpleNamespace(**dict(vars(legacy),methods=methods,broader=broader,raw=raw))
    return compose(source)


def run(folder,i):
    with geometry.for_runtime(edition):
        if geometry.describe(registered()[0]).width!=3657:raise ValueError('Source geometry not active')
    with (folder/'ACTIONS.jsonl').open() as journal:
        last=json.loads(next(reversed(journal.readlines())))
    keys=[(last[side]['session'],last[side]['sequence']) for side in ('before','after')]
    end_token=final_pair.set(frozenset(keys))
    observations={};token=extra.set(observations)
    try:report=build(i==10).adjudicate(folder,edition.__name__,i in (8,9))
    finally:
        extra.reset(token)
        final_pair.reset(end_token)
    assert report['signature']==registered()[0].metadata() and observations
    report['timer_observations']=len(observations)
    report['timer_active_observations']=sum(any(r['original']) for r in observations.values())
    report['timer_mismatches']=sum(r['original']!=r['simulator'] for r in observations.values())
    report['terminal_pairs']=[r['terminal'] for r in observations.values() if 'terminal' in r]
    report['last_decision_pair']={phase:observations[key]['public'] for phase,key in zip(('before','after'),keys) if key in observations and 'public' in observations[key]}
    return report
