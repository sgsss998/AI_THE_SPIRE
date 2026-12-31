from pathlib import Path
from .. import original,plan

LOCAL=Path(__file__).resolve().parent


def stage(root):
    result=original.stage(root)
    p=root/'original_peer.py';source=p.read_text()
    anchor='time.sleep(.2);issue(cmd);query=time.monotonic()+6;deadline=time.monotonic()+100'
    assert source.count(anchor)==1
    p.write_text(source.replace(anchor,"if index not in (163,164):time.sleep(.2)\n                issue(cmd);query=time.monotonic()+6;deadline=time.monotonic()+100"))
    return result


def run():
    assert plan.io.sha(plan.HERE/'FILES.json')=='e8dcc60890f41e6d24ca3fb174bda2fe6ac4571d7e56aefc35c00a4e33157af2'
    capture=original.bind(original.run,HERE=LOCAL,build=original.bind(plan.build,HERE=LOCAL),stage=stage)
    capture(3839,'fast')


if __name__=='__main__':run()
