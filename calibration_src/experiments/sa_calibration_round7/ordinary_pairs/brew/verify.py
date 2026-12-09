"""Replay every historical incomplete hand decision holding Entropic Brew and independently roll the original pool."""
import gzip,json
from ...selection_inventory.targeted_belt.verify import resolve
from ... import campaign,physical_cards_and_bronze as parent,complete_ordinary_parties as historical
from ...death_family.verify import step,to
from ...wall.verify import legal
from . import candidate,session

def run():
    edition=candidate.wrap(parent)
    directory=campaign.HERE/'regression'/historical.interface_signature().state_sha256
    cases=campaign.read(directory/'PARTIAL_MENUS.json')['cases']
    with gzip.open(directory/'games.jsonl.gz','rt') as source:
        paths={r['seed']:r['actions'] for line in source if (r:=json.loads(line))['incomplete_action_sets']}
    out=[]
    for case in cases:
        seed=case['seed']
        for point in case['findings']:
            slot=next((j for j,n in enumerate(point['potions']) if n==session.effects.BREW),None)
            if slot is None or point['selection']!=21:continue
            prefix=paths[seed][:point['index']]
            e,s,f=to(edition,seed,prefix);raw=e._source._env
            assert f.supported_actions[70+slot] and f.supported_actions[105+slot]
            words=session.reader().stream(raw)
            ids,final=session.forecast(words,int(f.state.vector[16]))
            after=step(s,f,70+slot)
            assert not edition.checks.audit_frame(after) and not edition.checks.audit_transition(f,70+slot,after)
            assert after.state.vector[17+slot]==0 and tuple(session.reader().stream(raw))==final
            assert [n-session.GRANT for n in after.state.vector[session.START:session.START+50] if n>session.GRANT]==ids
            old,controls=resolve(s,after)
            if any(n>session.GRANT for n in old.state.vector[session.START:session.START+50]):
                raise ValueError(('Expected physical hand choice to settle',seed,point['index'],legal(old)))
            expected=list(after.state.vector[17:22])
            if session.effects.base.SOZU not in after.state.vector[32:112:2]:
                for wire in ids:
                    for j in range(int(after.state.vector[16])):
                        if expected[j]==0:
                            expected[j]=wire
                            break
            assert old.state.vector[17:22]==tuple(expected),(seed,point['index'],controls,old.state.vector[17:22],expected,old.page)
            out.append(dict(seed=seed,step=point['index'],floor=point['floor'],slot=slot,old=point['legal'],
                            prior_words=words,generated=ids,final_words=final,queued=after.state.vector[session.START:session.START+50],
                            held_after=old.state.vector[17:22],new_menu=legal(f),complete=f.policy_mask is not None,controls=controls))
            if len(out)%10==0:print(seed,len(out),flush=True)
    assert len(out)==50
    campaign.write(session.HERE/'BRANCHES.json',dict(cases=out,fixture_source='historical regression, 704 games',original_pool=campaign.sha(session.effects.HERE/'ORIGINAL.json')))
if __name__=='__main__':run()
