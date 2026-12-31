"""Alter independently witnessed payouts, shuffled card occurrences and random inputs and require rejection."""
from . import source,session,edition

def run():
    out=[];sig=edition.interface_signature().state_sha256
    for i in (5386,8229,4586,9102):
        c=source.files.read(source.HERE/f'CASE_{i}.json');e,s,f=source.c.replay(edition,c['job'],c['prefix'][:-1]);start=session.randoms(e)
        owner=e._inner.delegate;original=owner._capture;bag={}
        def observe(packet):
            change=owner._transition
            if change and change[2]:bag.update(offer=change[2],raw=packet.state.vector)
            return original(packet)
        owner._capture=observe
        f=source.c.step(s,f,c['prefix'][-1]);live=session.randoms(e);o=bag['offer'];v=o.vector;w=bag['raw'];args=(o.name,o.physical,v,w,start,live)
        assert session.settle(*args) is not None and not f.action_gaps
        def expect(name,index,value):
            parts=list(args);parts[index]=value
            assert session.settle(*parts) is None,(i,name)
            bad.append(name)
        def vector(a,index,value):return a[:index]+(value,)+a[index+1:]
        bad=[];expect('different event',0,'The Cleric');expect('different option',1,1)
        expect('wrong number of physical steps',5,tuple([live[0]+1,*live[1:]]))
        expect('wrong actual HP',3,vector(w,0,w[0]-1))
        expect('wrong actual gold',3,vector(w,2,w[2]+1))
        expect('wrong final relic random counter',5,tuple([live[0],(*live[1][:2],live[1][2]+1),*live[2:]]))
        expect('altered event receipt identity',2,vector(v,9,0))
        if o.name==session.FISH:
            expect('different relic pool outcome',5,(*live[:3],tuple(z+(1234,) for z in live[3])))
            expect('wrong permanent curse',3,vector(w,706+2*(int(w[22])-1),w[706]))
            expect('wrong final shuffle random counter',5,(live[0],live[1],(*live[2][:2],live[2][2]+1),live[3]))
        if i==8229:
            changed=[j for j,(a,b) in enumerate(zip(session.events.deck(v),session.events.deck(w))) if a!=b]
            assert len(changed)==2
            expect('wrong one of the two upgraded occurrences',3,vector(w,707+2*changed[0],0))
        if 105 in source.c.legal(f):
            previous=f;f=source.c.step(s,f,105);assert not f.action_gaps and source.c.legal(f)==[110]
            try:s.step(110,frame_id=previous.frame_id,action_version=previous.action_version)
            except (ValueError,RuntimeError):bad.append('expired event frame')
            else:raise AssertionError('A consumed old potion frame remained reusable')
        out.append(dict(index=i,rejected=bad))
    folder=source.HERE/'replays'/sig;folder.mkdir(parents=True,exist_ok=True);source.files.write(folder/'CONTROLS.json',dict(signature=sig,negative_cases=out));print(out,flush=True)
if __name__=='__main__':run()
