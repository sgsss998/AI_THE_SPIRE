"""Identify the event entry and any intervening inventory choices in the original development history."""
from . import survey
from ... import campaign
def inspect(index):
    data=campaign.read(survey.HERE/f'{index}.json');job=data['job']; words=job['process_rng']
    e=survey.current.make_engine(process_words=words['initial_words'],purchase_sound=words['shop_pitch'])
    s=survey.current.make_session(e);f=s.reset(job['seed']);rows=[]
    for i,a in enumerate(data['actions']):
        facts=[i,a,f.page,list(f.state.vector[3:10]),list(f.state.vector[17:22]),survey.legal(f)]
        f=survey.step(s,f,a)
        if i>=len(data['actions'])-7:rows.append(facts)
    print(index,rows,flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:list(pool.map(inspect,[1073,1363,1562,1585,1620]))
