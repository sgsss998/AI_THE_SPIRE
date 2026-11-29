from .source import HERE,EXISTING,sim,campaign,current
from . import belt_edition as edition
def run():
    g=campaign.read(HERE/'saved-dex-51.json');line=g['actions'][:];full=campaign.read(EXISTING/'full-catalyst.json')
    e,s,f=sim.at(edition,g['seed'],line);base=current(e,f)
    print('restored',base['legal'],flush=True)
    for a in full['actions'][g['problem']['index']:]:
        if not f.supported_actions[a]:break
        line.append(a);f=sim.step(s,f,a)
    out=dict(seed=g['seed'],actions=line,fixed=base,end=current(e,f))
    campaign.write(HERE/'DEX_AFTER_CULTIST.json',out)
    print('next',len(line),out['end']['floor'],out['end']['legal'],out['end']['gaps'],flush=True)
if __name__=='__main__':run()
