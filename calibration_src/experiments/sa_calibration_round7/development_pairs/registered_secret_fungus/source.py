"""Recover the living dual-Fungi fight immediately before Secret Technique, on its signed route."""
from pathlib import Path
from ..registered_wing_and_split import edition
from ..registered_remaining_deaths.capture import replay, snapshot, step, d
from ..registered_looter_terminal.audit import read_packed
HERE = Path(__file__).resolve().parent
def run():
    path, = (HERE.parent/'registered_wing_and_split/cohort').glob('*/*/routes/9111.json.gz')
    run = read_packed(path)
    job, actions = run['identity']['job'], run['row']['actions']
    assert run['identity']['signature'] == edition.interface_signature().state_sha256
    assert len(actions) == 116 and actions[-2:] == [0,111]
    engine, session, frame = replay(edition, job, actions[:-2])
    def view(f):
        b = snapshot(engine,f)
        return dict(b, page=f.page, rights=[i for i,k in enumerate(f.supported_actions) if k], gaps=f.action_gaps)
    before=view(frame)
    assert before['names'][before['piles'][0][0][0]-1] == 'Secret Technique'
    assert [x['hp'] for x in before['rows']['rows']] == [2,16]
    frame=step(session,frame,0)
    menu=view(frame)
    assert frame.page=='R7_SECRET_TECHNIQUE_GRID' and menu['rights']==list(range(110,115))
    final=view(step(session,frame,111))
    d.write(HERE/'CASE_9111.json',dict(job=job,route=d.sha(path),version=run['identity']['signature'],actions=actions,
        before=before,menu=menu,after=final))
if __name__=='__main__':run()
