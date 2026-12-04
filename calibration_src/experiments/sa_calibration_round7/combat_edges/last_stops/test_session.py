import pytest

from experiments.sa_calibration_round7.death_family.verify import step, to
from experiments.sa_calibration_round7.combat_edges import survey as disk
from experiments.sa_calibration_round7.combat_edges.last_stops import candidate, session, survey, verify


@pytest.mark.parametrize("seed", sorted(verify.GROUPS))
def test_earlier_input_reaches_intended_body_and_each_legal_choice(seed):
    r=next(r for r in survey.rows() if r["seed"]==seed)
    checks=verify.job(r)
    assert len(checks["branches"])==len(checks["actions"])>0


def test_explosion_requires_the_actual_damage_and_poison():
    u=next(u for u in disk.read(survey.HERE/"LINEAGE.json") if u["seed"]==8000040)
    ev,=u["events"]
    r=next(r for r in survey.rows() if r["seed"]==8000040)
    e,s,f=to(candidate,r["seed"],r["actions"][:ev["k"]])
    a=e._source._current.raw_base; g=step(s,f,170); b=e._source._current.raw_base
    actors=session.base.r3.ordinary.observer().inspect(e._source._env)["rows"]
    assert session.explosion_resolved(a,b,0,actors,170)
    altered=list(b);altered[1046]+=1
    assert not session.explosion_resolved(a,altered,0,actors,170)
    assert not session.explosion_resolved(a,b,0,actors,10)


def test_without_the_observed_death_no_receipt_carries_over():
    r=next(r for r in survey.rows() if r["seed"]==17000044)
    e,s,f=to(candidate,r["seed"],r["actions"]);raw=e._source._current;w=session.base.r3.ordinary.observer().inspect(e._source._env)
    assert session.checked(survey.page(s)._source,w,{},raw) is None

def test_original_game_records_the_triggers():
    assert len(verify.retail_rules()["methods"])==7
