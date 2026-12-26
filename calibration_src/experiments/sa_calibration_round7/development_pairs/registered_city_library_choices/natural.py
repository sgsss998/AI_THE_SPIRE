from . import candidate,source
from ..registered_dagger_roster.integration import geometry_for
from ..calibrated_worker import build
import gzip,json

def run():
    record=source.files.read(source.HERE/'SOURCE_3934.json')
    candidate.runtime.parent_edition=candidate.parent
    worker=build(geometry_for(candidate.runtime,candidate.parent.geometry))
    _,text=worker(record['job'],candidate.__name__,2000);row=json.loads(text)
    assert row['actions'][:353]==record['inputs'] and row['determinism']['matched']
    path=source.HERE/'ROUTE_3934.json.gz';path.write_bytes(gzip.compress(text.encode(),mtime=0))
    out=dict(index=3934,old_stop=353,steps=len(row['actions']),floor=row['engine_floor'],end=row['reason'],
             gaps=row['cause'],incomplete=row['incomplete_action_sets'],first_partial=row['first_partial'],
             first_semantic=row['first_semantic'],route=source.files.sha(path),signature=candidate.interface_signature().state_sha256)
    source.files.write(source.HERE/'NATURAL_3934.json',out);print(out,flush=True)
if __name__=='__main__':run()
