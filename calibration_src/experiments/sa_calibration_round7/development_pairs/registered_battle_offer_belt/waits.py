"""Hold each fast Fungi potion boundary without sending a gameplay input; retain every state change."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from . import original,source
from ..registered_setup_optional import original as fixture

def run(index):
    label=source.HERE/f'DELAY_FUNGI_{index}.json'
    if label.is_file():return
    base=source.files.read(source.HERE/'CAUSAL_FUNGI.json')
    cfg=dict(base['cfg']);cmds=list(cfg['commands']);cmds.insert(index,'hold');cfg['commands']=cmds
    # At hold, read the waiting frame. Do not issue any action while the underlying death timer runs.
    text=original.driver().replace("or w==previous:continue","or (w==previous and not (rows and rows[-1]['command']=='hold')):continue")
    text=text.replace("if mode=='stop_after':","""if rows and rows[-1]['command']=='hold':
                file=root/'held_states'
                if not file.exists():continue
                traces=[json.loads(v) for v in file.read_text().splitlines() if v.endswith('}')]
                if len(traces)<151:continue
                rows[-1]['held_states']=traces
                if (root/'holding').exists():(root/'holding').unlink()
            if mode=='hold':
                if not w['enemies'][0]['gone'] or not w['enemies'][0]['powers']:continue
            elif mode=='stop_after':""").replace("if mode in ('undo','replace'):","""if mode=='hold':
                (root/'holding').touch();continue
            if mode in ('undo','replace'):""")
    sample="""if(Files.exists(root.resolve("holding"))){
        AbstractMonster m=r.monsters.monsters.get(0);java.lang.reflect.Field timer=AbstractMonster.class.getDeclaredField("deathTimer");timer.setAccessible(true);
        JsonObject measured=new JsonObject();measured.addProperty("timer",timer.getFloat(m));measured.addProperty("dead",m.isDead);
        measured.addProperty("identity",System.identityHashCode(m));measured.add("state",out);
        Files.write(root.resolve("held_states"),(measured.toString()+"\\n").getBytes("UTF-8"),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }"""
    eye_src=original.witness().replace("String text=out.toString();",sample+"String text=out.toString();")
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root),'-Dspire.settledstate.enable=true']
    with TemporaryDirectory() as tmp:
        d=Path(tmp);room=d/'CurlRoom.java';room.write_text(original.room());eye=d/'FixtureHand.java';eye.write_text(eye_src);driver=d/'peer.py';driver.write_text(text)
        r=fixture.live.run(cfg['seed'],'double-fungi-offer-measured-'+str(index),[room,eye,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java'],driver,prep)
        r['peer']=source.files.sha(driver)
    r.pop('last',None);r.update(cfg=cfg,spec=[6213,'idle',index,-1],began_with_lethal=True,case=base['case'])
    left=r['rows'][index];right=r['rows'][index+1];a=dict(left['witness']);b=dict(right['witness']);old=a.pop('enemies');new=b.pop('enemies')
    assert left['command']=='hold' and a==b and old[1:]==new[1:] and (old[0]|{'powers':{}})==(new[0]|{'powers':{}}) and old[0]['powers']=={'Spore Cloud':2,'Weakened':1}
    assert left['menu']==right['menu'] and left['rights']==right['rights'] and left['inventory']==right['inventory']
    traced=left.pop('held_states');assert len(traced)>=151 and len({v['identity'] for v in traced})==1
    expected=left['witness'];hearts=[];timers=[];previous=None;compressed=[]
    for tick,m in enumerate(traced):
        o=dict(m['state']);actors=o.pop('enemies');assert o=={k:v for k,v in expected.items() if k!='enemies'} and actors[1:]==old[1:] and (actors[0]|{'powers':{}})==(old[0]|{'powers':{}})
        hearts.append(actors[0]['powers']);timers.append(m['timer']);z=[m['timer'],m['dead'],actors[0]['powers']]
        if z!=previous:compressed.append([tick,z]);previous=z
    if left['screen']=='CARD_REWARD':
        assert min(timers)==max(timers) and hearts[0]==hearts[-1]==old[0]['powers']==new[0]['powers']
    else:assert timers[-1]<0<timers[0] and hearts[-1]==new[0]['powers']=={}
    left['hold_trace']=dict(samples=len(traced),actor=traced[0]['identity'],timer_and_powers=compressed,all_other_witness_fields_equal=True)
    source.files.write(label,r);print(label.name,left['screen'],right['screen'],flush=True)
if __name__=='__main__':
    import sys
    for index in (map(int,sys.argv[1:]) if sys.argv[1:] else range(1,6)):run(index)
