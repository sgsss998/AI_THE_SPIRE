"""Pure adapter usable by the independent original-game recorder, without any simulator import."""
ORDER=(0,2,3,6)
IDENTITIES=('spikeslimem','spikeslimel','spikeslimem','acidslimem','slimeboss','acidslimel','acidslimem')
def normalized(value):return ''.join(c.lower() for c in value if c.isalnum())
def fold(raw):
    g=raw['game_state'];cb=g.get('combat_state') or {};actors=cb.get('monsters',[])
    if len(actors)!=7:return None
    if tuple(normalized(m['id']) for m in actors)!=IDENTITIES or any(actors[i]['current_hp']>0 for i in (1,4,5)):
        raise ValueError('Unknown seven-position original roster')
    return dict(raw,game_state=dict(g,combat_state=dict(cb,monsters=[actors[i] for i in ORDER])))

def expanded(old):
    if 10<=old<60:
        target,item=divmod(old-10,10);pos=ORDER[target]
        return (10+10*pos+item if pos<5 else 193+10*(pos-5)+item),f'play {item+1} {pos}',pos
    if 75<=old<100:
        target,item=divmod(old-75,5);pos=ORDER[target]
        return (75+5*pos+item if pos<5 else 213+5*(pos-5)+item),f'potion use {item} {pos}',pos
    return old,None,None
def inventory(raw,legacy,action):
    subset=fold(raw)
    if subset is None:raise ValueError('Expected seven physical monsters')
    result={}
    for number in legacy(subset):
        aid,cmd,_=expanded(number)
        if aid in result:raise ValueError('Duplicate physical command')
        result[aid]=cmd if cmd is not None else action.from_id(number).to_command()
    return result

class PhysicalAction:
    def __init__(self,original,number,command,position):
        self.origin,self.number,self.command=original,number,command
        self.target_index=position+1
    def __getattr__(self,name):return getattr(self.origin,name)
    def to_command(self):return self.command
    def to_id(self):return self.number

def select(snapshot,previous,tools,older):
    raw=snapshot['raw'];subset=fold(raw)
    if subset is None:return older(snapshot,previous,tools)
    a,cmd,key,original,legal,reason=older(dict(snapshot,raw=subset),previous,tools)
    num,physical,position=expanded(a)
    full=[expanded(k)[0] for k in legal]
    if physical is not None:cmd=physical;original=PhysicalAction(original,num,cmd,position)
    return num,cmd,key,original,sorted(full),reason
