from ...late_shops.courier.supplies.session import reader
from ...match_board.observation import faces
from . import sample,candidate
def run():
    e,s,f=sample.at(sample.MATCH,candidate,278);env=e._source._env
    raw=reader().snapshot(env)['card'];state=(raw[1],raw[2],raw[0])
    f=sample.step(s,f,111);init=faces(e,f);ids=e._source._backend.CARD_IDS
    sample.write(sample.HERE/'MATCH_START.json',dict(seed=sample.MATCH,floor=int(f.state.vector[3]),card_rng=state,
        expected=[ids[int(init[2*i])-1] for i in range(12)]))
if __name__=='__main__':run()
