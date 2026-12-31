from .archive import HERE,campaign
from . import edition
from ..position import position
from ...following_combat.capture import replay,step

def run():
    case=campaign.read(position.MATCH/'followup/6585.json');actions=campaign.read(position.HERE/'NATURAL.json')['actions'];e,s,f=replay(edition,case['job'],[])
    want=edition.interface_signature().state_version.split('+');rows=[];last=None
    for i in range(377):
        actual=f.state.state_version.split('+');lost=[n for n in want if n not in actual];gained=[n for n in actual if n not in want];key=(lost,gained)
        if key!=last:rows.append(dict(step=i,floor=f.state.vector[3],page=f.page,lost=lost,gained=gained,state_eq=f.state.state_version==edition.interface_signature().state_version));last=key
        if i<376:f=step(s,f,actions[i])
    campaign.write(HERE/'FRAME_VERSIONS.json',dict(states=377,periods=rows,final_matches=actual==want))
    print(rows)
if __name__=='__main__':run()
