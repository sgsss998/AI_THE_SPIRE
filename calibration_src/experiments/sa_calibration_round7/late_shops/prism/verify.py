"""Buy on each historical page and select public actions until the first live combat."""
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round6.reference import read,write
from ...death_family.thief_rewards.observation.build import build
from ...wall.verify import step,legal
from .. import survey
from ..remaining_goods import current
from . import session
HERE=Path(__file__).parent
def main():
    with TemporaryDirectory() as tmp:reader=build(tmp,HERE/'slot.cpp','_r7_shop_prism_slot')
    games=read(survey.HERE/'remaining_goods/COHORT.json')['games']
    archive={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')};result=[]
    for match in games:
        for page in match['shops']:
            offer=next((d for d in page['missing'] if d['item']=='PRISMATIC_SHARD'),None)
            if offer is None:continue
            seed=match['seed'];r=archive[seed];e=session.install(current.make_engine());s=current.make_session(e);f=s.reset(seed)
            for a in r['actions'][:page['step']]:f=step(s,f,a)
            v=e._inner._parent.state.vector;complete=f.policy_mask is not None
            f=step(s,f,offer['action']);w=e._inner._parent.state.vector
            assert session.settlement(v,w,offer['slot']);trail=[]
            for j in range(30):
                if f.state.vector[7]:break
                permitted=set(legal(f))
                # From the bought-shard branch, leave and take the first affordable public route.
                if f.page=='SHOP_SCREEN':a=178
                elif f.page=='SHOP_ROOM':a=171
                elif f.state.vector[6]==5:a=min(k for k in permitted if 110<=k<170)
                elif 171 in permitted:a=171
                elif 176 in permitted:a=176
                elif 178 in permitted:a=178
                elif f.page.startswith('REST') and 110 in permitted:a=110
                elif 110 in permitted:a=110
                else:break
                trail.append([f.page,a]);f=step(s,f,a)
            assert f.state.vector[7],(seed,trail,f.page,legal(f))
            offset,slots=reader.slots(e._source._env);assert slots==f.state.vector[offset]==1
            result.append(dict(seed=seed,stage=page['step'],menu_complete=complete,paid=int(v[2]-w[2]),retained=[int(x) for x in session.store.stock.relics(w)[-1]],
                     next_combat_floor=int(f.state.vector[3]),actions_to_combat=trail,vector_offset=offset,permanent_empty_orb_slots=slots))
    write(HERE/'BRANCHES.json',result)
if __name__=='__main__':main()
