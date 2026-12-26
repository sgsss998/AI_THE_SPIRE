"""Cover all five shop messages prospectively at the same Mirror without changing any game commands."""
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from ..registered_mirror_between import original
from ..registered_shop_acquisitions.gift_purchase import instant

HERE=Path(__file__).resolve().parent
files=original.visual.original.source.files
def payment(words,deck,pitch):
    stream=instant.effects.Sequence((*words,0))
    for _ in range(deck+int(pitch)):stream.next()
    stream.integer(3)
    message=stream.integer(5)
    stream.next();stream.next()
    return message,stream

def generate():
    """Select inputs solely by the upcoming message, before running the original."""
    cases={}
    for trial in range(1000):
        digest=sha256(f'R7 Mirror merchant phrase {trial}'.encode()).digest()
        words=[int.from_bytes(digest[p:p+8],'big') for p in (0,8)]
        msg,stream=payment(words,21,True)
        if msg not in cases:
            cases[msg]=dict(trial=trial,initial=words,message=msg,post_payment=list(stream.state()[:2]))
        if len(cases)==5:break
    assert len(cases)==5
    return [cases[k] for k in range(5)]

def run(item):
    case,repeat=item
    group=HERE/f"message_{case['message']}"
    group.mkdir(exist_ok=True)
    original.run((4101,repeat),words=case['initial'],folder=group,speech=HERE/'Speech.java')
def main():
    cases=generate()
    plan=HERE/'INPUTS.json'
    if plan.exists():assert files.read(plan)==cases
    else:files.write(plan,cases)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run,[(c,n) for n in (1,2) for c in cases]))
if __name__=='__main__':main()
