"""Compare all original menu choices, effective belt rights, resources, physical instances and both RNG words."""
import os,json,traceback,sys
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired as earlier
from . import session,source,edition,original

def run_one(name,e,s,f,case):
    doc=source.campaign.read(source.HERE/f'ORIGINAL_{name}.json')
    assert doc['source']==RETAIL and doc['status']=='settled' and doc['case']==source.campaign.sha(source.HERE/f"SOURCE_{case['index']}.json")
    assert doc['script']==original.SCRIPTS[name] and len(doc['rows'])==len(doc['script'])+1
    is_aug=case['index']==1052;initial=doc['rows'][0]['deck'];rng0=case['rng'];held=case['relics'];found=[];rejected={row['index'] for row in doc.get('rejected',[])}
    if not is_aug and name!='lib_rest':
        trace=doc['trace'];assert list(map(int,trace['random']))==case['end'] and [c[:2] for c in trace['physical']]==case['offers']
    picked=[];marks=[]
    for j,row in enumerate(doc['rows']):
        v=f.state.vector;op=row.get('task');mask=set(source.legal(f))
        active=f.page in (session.AUG_PAGE,session.PAGE)
        model_page='GRID' if active else 'EVENT' if f.page=='PERMANENT_CARD_LEAVE' or v[6]==1 else 'MAP' if v[6]==5 else f.page
        assert list(v[:4])==row['stats'] and [[e._source._backend.CARD_IDS[k-1],n] for k,n in session.book.deck(v)]==[c[:2] for c in row['deck']]
        assert [[earlier.native_relic(k),n-1] for k,n in session.book.relics(v)]==row['relics']
        assert [source.previous.POTIONS.get(k,'Potion Slot') for k in v[17:17+int(v[16])]]==[c[0] for c in row['belt']]
        compressed=name=='lib_rest' and model_page=='MAP' and op=='leave' and row['screen']=='EVENT'
        assert (model_page==row['screen'] or compressed),(name,j,model_page,row['screen'])
        if row['screen']!='MAP':
            options=row['choices' if is_aug else 'options'];expected=set(range(110,110+len(options)))
            expected|={105+i for i,(_,_,drop) in enumerate(row['belt']) if drop}
            expected|={70+i for i,(_,use,_) in enumerate(row['belt']) if use}
            assert ('confirm' not in row['commands']) and ('cancel' not in row['commands'])
            if compressed:assert options==['leave'] and expected-{110}=={a for a in mask if 70<=a<110}
            else:assert mask==expected,(name,j,sorted(mask),sorted(expected),f.action_gaps)
        if active:
            cards=row['shown' if is_aug else 'cards'];assert [c[:2] for c in cards]==case['offers']
            assert [[e._source._backend.CARD_IDS[int(v[323+j*6])-1],int(v[324+j*6])] for j in range(len(cards))]==case['offers']
            if is_aug:
                assert [int(v[2684+j])-203 for j in range(len(cards))]==[initial.index(c) for c in cards]
                assert [cards[j] for j in range(len(cards)) if v[325+j*6]]==row['selected']
                assert len(row['selected'])==v[28] and not row['cancel'] and not row['confirm'] and row['deck']==initial
            else:
                assert row['cards']==doc['trace']['physical'] and not row['selected'] and not row['confirm']
        rng=session.aug.reader().streams(e._source._env)[1] if is_aug else session.book.library.reader().random_state(e._source._env)
        expected_rng=row['rng'] if is_aug else (rng0 if j==0 or name=='lib_rest' else case['end'])
        assert list(rng)==expected_rng,(name,j,rng,expected_rng)
        if op and j in rejected:
            denied=70 if op=='use0' else 173
            assert denied not in mask;marks.append(dict(step=j,rejected=denied));continue
        if op:
            if op.startswith('slot'):
                idx=int(op[4:]);picked.remove(idx) if idx in picked else picked.append(idx)
            aid=105+int(op[-1]) if op.startswith('drop') else 110+int(row['cmd'].split()[1])
            if not compressed:
                old=f;f=source.step(s,f,aid)
                assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,aid,f)
            marks.append(dict(step=j,script=op,aid=aid,compressed=compressed))
        if op=='leave' and name!='lib_rest':
            kept=row['deck']
            if is_aug:
                assert kept[:-2]==[c for k,c in enumerate(initial) if k not in picked]
                new=kept[-2:];assert len(set(c[2] for c in new))==2 and not {c[2] for c in initial}&{c[2] for c in new}
            else:
                c=doc['rows'][j-1]['cards'][int(doc['rows'][j-1]['task'][4:])]
                assert kept[:-1]==initial and kept[-1][:2]==c[:2] and kept[-1][2]!=c[2] and kept[-1][2] not in {x[2] for x in initial}
    return dict(name=name,raw=source.campaign.sha(source.HERE/f'ORIGINAL_{name}.json'),frames=len(doc['rows']),commands=marks,denied=len(rejected),end_stats=doc['rows'][-1]['stats'],end_rng=list(rng))
def fork_test(fn,*args):
    read,write=os.pipe();pid=os.fork()
    if pid==0:
        os.close(read)
        try:out={'answer':fn(*args)}
        except BaseException:out={'error':traceback.format_exc()}
        with os.fdopen(write,'w') as handle:json.dump(out,handle)
        os._exit(0)
    os.close(write)
    with os.fdopen(read) as inp:out=json.load(inp)
    _,code=os.waitpid(pid,0)
    if code or 'error' in out:raise AssertionError(out)
    return out['answer']
def run(i):
    case=source.campaign.read(source.HERE/f'SOURCE_{i}.json');e,s,f=source.before(i,edition);results=[]
    for name in original.SCRIPTS:
        if name.startswith('aug')!=(i==1052):continue
        results.append(fork_test(run_one,name,e,s,f,case))
    source.campaign.write(source.HERE/f'PAIRS_{i}.json',dict(version=edition.interface_signature().state_sha256,checks=results))
    print(i,[(r['name'],r['frames'],r['denied']) for r in results],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (1052,2353):run(i)
