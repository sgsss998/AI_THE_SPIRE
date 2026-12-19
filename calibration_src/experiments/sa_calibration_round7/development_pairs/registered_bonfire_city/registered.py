"""Bind the original policy's actual choice to the matching native physical-instance branch."""
import gzip,json
from . import source,edition,paired

def run():
    io=source.campaign;p=source.HERE;case=io.read(p/'CASE.json');rec=io.read(p/'RETAIL_registered_pick.json')
    data=json.loads(gzip.decompress((p/'ROUTE.json.gz').read_bytes()));actions=data['actions'][case['registered']:case['registered']+5]
    assert actions==[110,110,129,172,110]
    e,s,f=paired.opening();rows=[]
    for index,row in enumerate(rec['rows']):
        surface=source.current(e,f);assert list(surface['stats'][:5])==row['stats'] and list(surface['rng'])==row['rng']
        assert surface['held']==row['held'] and list(surface['keys'])==row['keys'] and [c[:2] for c in surface['master']]==[c[:2] for c in row['deck']]
        if index==3:assert row['preview_uuid']==rec['rows'][0]['deck'][20][2] and row['deck'][20][0]=='Noxious Fumes'
        if index>=4:assert row['deck']==rec['rows'][0]['deck'][:20]+rec['rows'][0]['deck'][21:]
        rows.append(dict(after=case['registered']+index,action=actions[index] if index<len(actions) else None,
            screen=f.page,actor_hp=list(f.state.vector[:2]),gold=f.state.vector[2],master_size=len(row['deck'])))
        if index<len(actions):f=paired.step(s,f,actions[index])
    io.write(p/'REGISTERED_SELECTION.json',dict(signature=edition.interface_signature().state_sha256,source=io.sha(p/'ROUTE.json.gz'),native=io.sha(p/'RETAIL_registered_pick.json'),rows=rows))
if __name__=='__main__':run()
