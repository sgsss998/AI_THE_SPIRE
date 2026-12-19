"""Independently compare retained seeds, physical card identities, actual potion queue, targets, and the next turn."""
import json
from collections import Counter
from .source import HERE,campaign,jobs,choices,snapshot,step,legal,replay,parent
from .candidate import wrap
from . import audit
from .session import GAP
from silent_env.runtime import StaleFrameError
MODULE=wrap(parent)
def projected(e,f):
    c=choices.cards(e);m=getattr(e,'_remaining_menu',None)
    if f.page==choices.HAND_PAGE:
        hand=[c[0][j] for j in m.layout.remaining];selected=[c[0][j] for j in m.layout.selected]
    else:hand=c[0];selected=[]
    return {'hand':hand,'selected':selected,'draw':c[2],'discard':c[1]}

def review(path,edition=MODULE):
    data=campaign.read(path);cfg=data['plan'];seed=cfg['seed'];job=next(x for x in jobs() if x[2]['seed']==seed)
    case,game,registration=job;n=case['partial_menus'][0]['index']
    e,s,f=replay(edition,registration,game['actions'][:n-1]);records=[];native_ids={};model_ids={};picked=None
    poison=seed==6000029;slot=0;uses=cfg['use']
    for index,actual in enumerate(data['rows']):
        w=actual['object_state'];cmd=actual.get('command');piles=projected(e,f);v=f.state.vector
        names=e._source._backend.CARD_IDS
        label=lambda c:(names[int(c[0])-1],int(c[2]))
        for k,pile in piles.items():
            # The closed retail screen retains stale selectedCards references; only its active window has a pending selection.
            native=w[k] if k!='selected' or w['ui']=='HAND_SELECT' else []
            if not index:
                assert [label(c) for c in pile]==[(c[1],c[2]) for c in native]
                for j,(left,right) in enumerate(zip(native,pile)):
                    native_ids[left[0]]=model_ids[right[1]]=(k,j)
            wanted=[(native_ids.get(x[0],('new',x[1])),x[1],x[2]) for x in native]
            got=[(model_ids.get(c[1],('new',label(c)[0])),*label(c)) for c in pile]
            assert got==wanted,(seed,cfg['mode'],index,cmd,k,got,wanted)
        if f.page==choices.HAND_PAGE:
            items=actual['belt'][0]
            expected={110+j for j in range(len(w['hand']))}|({179,172} if w['selected'] else set())
            if items[2]:expected.add(105)
            if items[1]:
                if poison:expected.update(75+5*j for j,x in enumerate(w['enemies']) if not x['gone'] and x['hp']>0)
                else:expected.add(70)
            assert legal(f)==sorted(expected) and f.policy_mask==f.supported_actions and not f.action_gaps and s.real_action_mask(frame_id=f.frame_id)==f.policy_mask
        physical=snapshot(e,f)['monsters']['rows']
        assert [(max(0,physical[j]['hp']),physical[j]['targetable']) for j in range(2)]==[(m['hp'],not m['gone']) for m in w['enemies']],(index,cmd,w['enemies'],physical[:2])
        def active_poison(m):return m['powers'].get('Poison',0) if not m['gone'] else 0
        assert [(m['powers'].get('POISON',0) if m['targetable'] else 0) for m in physical[:2]]==[active_poison(x) for x in w['enemies']]
        assert (v[991],v[920])==(w['powers'].get('Strength',0),w['powers'].get('Flex',0))
        if f.page==choices.HAND_PAGE:
            wire=audit.POISON if poison else audit.FLEX
            positions=[(j,a) for j,a in enumerate(w['queue']) if a[0]=='ApplyPowerAction']
            if poison:effects=[(j,wire*6+1+a[2]) for j,a in positions]
            else:effects=[(j,wire*6+k) for k,(j,a) in enumerate(positions)]
            codes=[(j,int(i)) for j,i in enumerate(v[3173:3223]) if i]
            assert codes==effects,(codes,effects)
            assert all(a[1]==(6 if poison else 5) for _,a in positions)
        if cmd=='confirm':picked=w['selected'][0][0];assert len(w['selected'])==1
        if cmd=='end':
            if poison:
                assert w['draw'][0][0]==picked and w['draw'][0][4] and piles['draw'][0][5]
            else:assert w['hand'][-1][0]==picked and w['powers']['Night Terror']==3
        records.append(dict(command=cmd,menu=legal(f),page=f.page,queued=list(v[3173:3223]),hp=[max(0,m['hp']) for m in physical[:2]],
                    targets=[bool(m['targetable']) for m in physical[:2]],native_uuid=picked,hand=[c[1] for c in w['hand']],
                    discard=[c[1] for c in w['discard']],native_powers=w['powers']))
        if not cmd:break
        if cmd.startswith('play'):aid=game['actions'][n-1]
        elif cmd.startswith('choose'):aid=110+int(cmd.split()[1])
        elif cmd.startswith('potion discard'):aid=105
        elif cmd.startswith('potion use'):aid=(75+5*int(cmd.split()[3])) if poison else 70
        elif cmd=='key CANCEL':aid=179
        else:aid={'confirm':172,'end':170}[cmd]
        before=f;f=step(s,f,aid)
        assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(before,aid,f)
        if cmd.startswith('potion'):
            try:step(s,before,aid)
            except StaleFrameError:pass
            else:raise AssertionError('A consumed potion was applied twice')
    return dict(source=campaign.sha(path),seed=seed,mode=cfg['mode'],when=cfg['when'],picked=cfg['pick'],frames=records)

def fixed(edition):
    outcomes=[]
    for case,game,j in jobs():
        e,s,f=replay(edition,j,[]);other,old,g=replay(parent,j,[]);changes=[]
        for i,a in enumerate(game['actions']+[None]):
            assert f.state.vector==g.state.vector and f.page==g.page and f.engine_steps==g.engine_steps and f.done==g.done
            if legal(f)!=legal(g):
                assert g.action_gaps==(GAP,) and not f.action_gaps and f.policy_mask==f.supported_actions
                changes.append(dict(i=i,old=legal(g),new=legal(f)))
            else:assert f.action_gaps==g.action_gaps
            if a is not None:f=step(s,f,a);g=step(old,g,a)
        assert f.done and [c['i'] for c in changes]==[q['index'] for q in case['partial_menus']]
        outcomes.append(dict(seed=j['seed'],inputs=len(game['actions']),floor=int(f.state.vector[3]),hp=f.state.vector[0],changes=changes))
    return outcomes

def main():
    import sys
    if 'fixed' in sys.argv:campaign.write(HERE/'FIXED.json',fixed(MODULE))
    if 'original' in sys.argv:
        rows=[]
        for p in sorted(HERE.glob('single-hand-*.json')):
            rows.append(review(p));print(p.name,len(rows[-1]['frames']),flush=True)
        assert len(rows)==10 and sum(len(r['frames']) for r in rows)==60
        campaign.write(HERE/'PAIRS.json',dict(edition=MODULE.interface_signature().metadata(),inputs=rows))
if __name__=='__main__':main()
