"""Keep pending Metallicize on a physically awakened Lagavulin while Dagger Throw requests a discard."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_louse_dagger_turn.session import DAGGER,ROWS,discard,decision_pages
from ..registered_ordinary_lethal import causal as known
from ...death_family.thief_rewards.observation.build import build
battle=known.horn.family;METAL=battle.STATUS['METALLICIZE'];ASLEEP=battle.STATUS['ASLEEP'];LAG=battle.MONSTERS['LAGAVULIN']+1
@lru_cache
def probe():
    with TemporaryDirectory() as t:return build(t,Path(__file__).with_name('shield.cpp'),'_r7_lagavulin_wake_control')

def install_engine(e):return e
def triggered(before,after,trial,move,real):
    hp,block=before[1],before[3]
    if (before[0]!=after[0] or before[0]!=LAG or before[2]!=after[2] or not before[6] or not after[6]
            or before[METAL]!=8 or not before[ASLEEP] or after[ASLEEP] or after[METAL] or after[3] or not 0<after[1]<hp):return False
    amount=int(hp-after[1])
    if not probe().cover_damage(trial,trial.steps,int(hp),int(block),amount) or not trial.is_valid(move) or not trial.step(move):return False
    shielded=ROWS(tuple(trial.observe()))[0];world=battle.r3.ordinary.observer().inspect(trial)
    return (world['input']==2 and shielded[1]==hp and not shielded[3] and shielded[ASLEEP]==before[ASLEEP] and shielded[METAL]==8
            and known.other_state_matches(real,trial) and known.blast.counter().same_streams(real,trial))

def install(owner):
    pages=decision_pages(owner);parent=pages._publish;back=pages._backing;saved=None;mark=None
    def publish(f):
        nonlocal saved,mark
        before=pages._source;old,saved=saved,None;out=parent(f);raw=back._raw;v=f.state.vector
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993]!=LAG or raw is not back._source._current:
            mark=None;return out
        row=ROWS(raw.raw_base)[0];env=back._source._env
        if discard(raw):
            act=getattr(pages,'_last_action',None)
            if old and old[0] is before and before.engine_steps+1==f.engine_steps and act in old[3]:
                if triggered(old[1],row,old[2],old[3][act],env):
                    mark=(tuple(v[3:10]),tuple(row[:7]),row[7])
            if mark and mark==(tuple(v[3:10]),tuple(row[:7]),row[7]) and not row[METAL] and not row[ASLEEP]:
                vec=list(out.state.vector)
                if vec[993]==LAG and vec[994]==row[1] and not vec[993+METAL]:
                    vec[993+METAL]=8;out=pages._current=replace(out,state=replace(out.state,vector=tuple(vec)))
            else:mark=None
            return out
        mark=None
        if row[6] and row[ASLEEP] and row[METAL]==8:
            choices={b.policy_id:b.simulator_id for b in raw.bindings if b.operation=='fixed' and 10<=b.policy_id<20
                and f.supported_actions[b.policy_id] and v[1253+6*(b.policy_id%10)]==DAGGER and raw.backend_mask[b.simulator_id]}
            if choices:saved=f,row,env.clone(),choices
        return out
    pages._publish=publish
    return owner
