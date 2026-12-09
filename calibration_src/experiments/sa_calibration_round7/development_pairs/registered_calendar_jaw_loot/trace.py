"""Read the real pre-end hand and the physical queue item left after Stone Calendar wins."""
from . import source,session

def run():
    data=source.files.read(source.HERE/"INPUT_3245.json")
    engine,s,frame=source.loot.replay(source.original.dead.elite.edition,data["job"],data["inputs"][:-1])
    def observe():
        queue,hand=session.witness().pending(engine._source._env)
        names=engine._source._backend.CARD_IDS
        return dict(q=[[names[k],j,mark,trigger,n] for k,j,mark,trigger,n in queue],
                    hand=[[names[k],j,upgraded] for k,j,upgraded in hand],raw_player=tuple(engine._raw.raw_base[900:930]),
                    raw_relics=source.chest.relics(engine._raw.raw_base))
    before=observe()
    source.loot.step(s,frame,data["inputs"][-1])
    source.files.write(source.HERE/"HAND_AND_QUEUE.json",dict(index=3245,input=source.files.sha(source.HERE/"INPUT_3245.json"),
                                                             pre=before,post=observe()))
if __name__=="__main__":
    run()
