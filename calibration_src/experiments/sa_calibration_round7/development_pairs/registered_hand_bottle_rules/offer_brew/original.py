"""Drive the original colorless potion reward and its still-filled Entropic Brew slot."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import other,original,source
from ..advanced import edition as origin
from ...registered_setup_optional import original as fixture

HERE=Path(__file__).resolve().parent
inputs=bind(other.inputs,parent=origin)
def run(spec):
    mode,index=spec
    path=source.HERE/'LATER_9005.json';case=source.campaign.read(path);cfg=inputs(case,0,'use')
    cfg['commands']=['potion use 1']+([] if mode=='retain' else ['potion '+mode+' 0'])+['pick '+str(index),'stop']
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);rf=root/'CurlRoom.java';wf=root/'FixtureHand.java';peer=root/'peer.py'
        template=other.room()
        if 'case "RITUAL"' not in template:
            template=template.replace('case "THIEVERY":','case "RITUAL":return new RitualPower(owner,amount,true);case "THIEVERY":')
        rf.write_text(template)
        wf.write_text(original.witness().replace('out.add("enemies",enemies);','''out.add("enemies",enemies);
            com.megacrit.cardcrawl.random.Random rr=AbstractDungeon.potionRng;JsonArray rng=new JsonArray();
            rng.add(Long.toUnsignedString(rr.random.getState(0)));rng.add(Long.toUnsignedString(rr.random.getState(1)));
            rng.add(Integer.toString(rr.counter));out.add("potion_rng",rng);'''))
        driver=other.peer().replace("elif mode=='unused':","""elif mode=='pick':
                if ui!='CARD_REWARD' or 'choose' not in rights:continue
            elif mode=='potion':
                if ui!='CARD_REWARD' or 'potion' not in rights:continue
            elif mode=='unused':""").replace('print(cmd,flush=True)',"print(cmd.replace('pick ','choose '),flush=True)")
        peer.write_text(driver)
        record=fixture.live.run(cfg['seed'],f'colorless-brew-{mode}-{index}',[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java'],peer,prepare)
        record['peer']=source.campaign.sha(peer)
    record.pop('last',None);record.update(cfg=cfg,case=source.campaign.sha(path))
    source.campaign.write(HERE/f'RETAIL_{mode}_{index}.json',record)
    print(mode,index,[(r['command'],r['screen'],r['witness']['belt']) for r in record['rows']],flush=True)

if __name__=='__main__':
    import sys
    jobs=[(m,int(i)) for m,i in (s.split(':') for s in sys.argv[1:])] if sys.argv[1:] else [(m,i) for i in range(3) for m in ('retain','use','discard')]
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(run,jobs))
