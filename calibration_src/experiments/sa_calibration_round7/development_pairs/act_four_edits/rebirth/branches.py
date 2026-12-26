from pathlib import Path
from .. import natural
from . import edition
from .session import FAIRY
HERE=Path(__file__).resolve().parent
def recover():
    g=natural.campaign.read(natural.HERE/'camp-wraith_form-first.json')
    branches=[]
    seq=g['actions'];e,s,f=natural.sim.at(edition,g['seed'],seq)
    data=lambda f:dict(page=f.page,hp=f.state.vector[0],done=f.done,mask=[i for i,b in enumerate(f.supported_actions) if b],gaps=f.action_gaps,monsters=[list(f.state.vector[k:k+10]) for k in (993,1045,1097)],pots=f.state.vector[17:19],turn=f.state.vector[902])
    root=data(f)
    for op in root['mask']:
        e,s,f=natural.sim.at(edition,g['seed'],seq);f=natural.sim.step(s,f,op);first=data(f);seq2=[]
        if 172 in first['mask']:
            f=natural.sim.step(s,f,172);seq2.append(172)
        branches.append(dict(op=op,first=first,suffix=seq2,after=data(f)))
    natural.campaign.write(HERE/'BRANCHES.json',dict(seed=g['seed'],input_steps=len(seq),root=root,branches=branches))
if __name__=='__main__':recover()
