"""Select a reached public position and record the commands as ordinary game controls."""
from .source import HERE,EXISTING,edition,sim,current,campaign
from ...death_family import session as corpses
from ...combat_edges.last_stops.choices.session import cards
from ...event_results.session import relics,deck
from ...shop_range.audit import REL
from ..fixed_hand_bottles.session import reader
def command(a):
    if a<10:return 'play '+str(a+1)
    if a<60:return 'play '+str((a-10)%10+1)+' '+str((a-10)//10)
    if a==170:return 'end'
    if 110<=a<120:return 'choose '+str(a-110)
    if a==172:return 'confirm'
    raise ValueError(a)
def position():
    g=campaign.read(EXISTING/'twin-first.json');n=len(campaign.read(EXISTING/'full-catalyst.json')['actions'])
    e,s,f=sim.at(edition,g['seed'],g['actions'][:n]);ids=e._source._backend.CARD_IDS;v=f.state.vector
    faces=lambda pile:[[ids[c[0]-1],*c[1:]] for c in pile]
    zone=cards(e);snap=current(e,f)
    origin=dict(seed=g['seed'],prefix=n,stats=list(v[:5]),held=[[REL[k],int(j)-1] for k,j in relics(v)],
            hand=faces(zone[0]),draw=faces(zone[2]),discard=faces(zone[1]),exhaust=faces(reader().exhaust(e._source._env)),
            master=[[ids[k-1],up] for k,up in deck(v)],keys=list(v[12:15]),snapshot=snap)
    sequence=[]
    for a in [*g['actions'][n:],None]:
        row=current(e,f);w=f.state.vector;row.update(gold=int(w[2]),action=a,command=command(a) if a is not None else None)
        if not f.done:
            r=e._raw;cs=cards(e);pile=cs[0];layout=r.hand_order
            row['visible']=[pile[i][1] for i in layout.remaining] if layout.active else [c[1] for c in pile]
            row['selected']=[pile[i][1] for i in layout.selected] if layout.active else []
        sequence.append(row)
        if a is not None:f=sim.step(s,f,a)
    result=dict(position=origin,rows=sequence,signature=edition.interface_signature().state_sha256)
    campaign.write(HERE/'TWINS_POSITION.json',result)
    print(origin['held'],origin['stats'],[(w['action'],w['page']) for w in sequence],flush=True)
if __name__=='__main__':position()
