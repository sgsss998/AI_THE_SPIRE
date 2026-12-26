"""Start before the genuine lethal card and observe the Fungi Beast through the next two potion inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules import other
from ..registered_setup_optional import original as fixture
from . import source,original

def run():
    i=6213;c=source.files.read(source.HERE/f'CASE_{i}.json');prefix=c['prefix'][:-1];e,s,f=source.old.hand.replay(source.parent,c['job'],prefix[:-1]);b=source.old.snapshot(e,f);a=prefix[-1];assert a<60 and b['rows']['rows'][0]['targetable'] and not c['before']['rows']['rows'][0]['targetable']
    cfg=bind(other.inputs,parent=source.parent)(dict(c,prefix=prefix,before=b,action=a,menu=dict(floor=int(b['stats'][3]),belt=[source.old.POTIONS.get(x) for x in b['belt'][:2]])),1,'use')
    cfg['commands']=[fixture.exits.command(a),'primary','potion use 1','offer 0','offer 0','stop']
    peer=original.driver().replace("elif mode in ('offer','skipoffer'):","""elif mode=='primary':
                if ui!='NONE' or 'potion' not in rights:continue
            elif mode in ('offer','skipoffer'):""").replace("print(cmd.replace('offer '","print(cmd.replace('primary','potion use 0').replace('offer '")
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root),'-Dspire.settledstate.enable=true']
    with TemporaryDirectory() as d:
        p=Path(d);j=p/'CurlRoom.java';j.write_text(original.room());w=p/'FixtureHand.java';w.write_text(original.witness());script=p/'peer.py';script.write_text(peer)
        result=fixture.live.run(c['job']['seed'],'occupied-offer-causal-spore',[j,w,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java'],script,prep);result['peer']=source.files.sha(script)
    result.pop('last',None);result.update(cfg=cfg,case=source.files.sha(source.HERE/f'CASE_{i}.json'));source.files.write(source.HERE/'CAUSAL_FUNGI.json',result)
    print([(r['command'],r['witness']['enemies'][0],r['witness']['powers']) for r in result['rows']],flush=True)
if __name__=='__main__':run()
