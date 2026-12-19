"""Execute real potion and picker operations from each registered pre-card state."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules import other,original
from ..registered_setup_optional import original as fixture
from . import source

def room():
    t=other.room().replace('case "RED_LOUSE":','''case "ACID_SLIME_S":return new AcidSlime_S(offset,0,0);
        case "GREMLIN_WIZARD":return new GremlinWizard(offset,0);
        case "FAT_GREMLIN":return new GremlinFat(offset,0);
        case "SNEAKY_GREMLIN":return new GremlinThief(offset,0);case "RED_LOUSE":''')
    t=t.replace('stage=1;AbstractDungeon.floorNum=', '''if(plan.get("room").getAsString().equals("MUSHROOM_EVENT")){
            stage=1;AbstractDungeon.floorNum=plan.get("floor").getAsInt();AbstractDungeon.overlayMenu.proceedButton.hide();
            EventRoom event=new EventRoom();AbstractDungeon.getCurrMapNode().room=event;
            com.megacrit.cardcrawl.events.RoomEventDialog.optionList.clear();
            com.megacrit.cardcrawl.events.exordium.Mushrooms mushrooms=new com.megacrit.cardcrawl.events.exordium.Mushrooms();
            event.event=mushrooms;mushrooms.onEnterRoom();
            return;
        }
        stage=1;AbstractDungeon.floorNum=''')
    # The Silent draws five and then another two from Ring of the Snake. Restore only after both draws.

    t=t.replace('if(!c.cardID.equals("AscendersBane"))', 'if(!(r.get(3).getAsInt()==-3 && r.get(4).getAsInt()==-3 && c.cost==-2 && c.costForTurn==-2))')
    return t.replace('case "THIEVERY":','''case "SHACKLED":return new GainStrengthPower(owner,amount);
        case "RITUAL":return new RitualPower(owner,amount,owner==AbstractDungeon.player);
        case "MAGNETISM":return new MagnetismPower(owner,amount);
        case "CONFUSED":return new ConfusionPower(owner);
        case "THIEVERY":''')

inputs=bind(other.inputs,parent=source.parent)
def path_for(index,slot,mode,target):return source.HERE/f'RETAIL_{index}_{slot}_{mode}_{target}.json'
def run(spec):
    i,j,mode,target=spec;file=path_for(*spec)
    if file.is_file():return
    later=mode.startswith('later_');mode=mode.removeprefix('later_').removeprefix('native_')
    path=next(source.HERE.glob(f'LATER_{i}_*.json')) if later else source.HERE/f'CASE_{i}.json';c=source.files.read(path)
    event=c['before']['source_phase'][2]==3
    if event:
        assert all(m['id']=='FUNGI_BEAST' for m in c['before']['rows']['rows']) and len(c['before']['rows']['rows'])==3
        b=c['before'];phase=b['source_phase'];restore=dict(c,before=dict(b,source_phase=[*phase[:2],5,*phase[3:]]))
    else:restore=c
    if later:
        from . import edition
        cfg=bind(other.inputs,parent=edition)(restore,j,'use')
    else:cfg=inputs(restore,j,'use')
    if event:cfg['room']='MUSHROOM_EVENT'
    g=c['menu']['page'].endswith('_GRID');potion=c['menu']['belt'][j]
    open_command=cfg['commands'][0]
    op='discard' if mode=='discard' else 'use';drink=f'potion {op} {j}'+(f' {target}' if op=='use' and target>=0 else '')
    if mode=='reject':drink='reject '+drink
    cmds=[open_command]
    if mode=='marked':cmds+=['choose 0']
    if mode!='retain':cmds+=[drink]
    if mode=='marked':cmds+=['undo']
    cmds+=['grid 0'] if g else ['choose 0','confirm']
    if mode not in ('retain','discard','reject') and potion in ('PowerPotion','SkillPotion','ColorlessPotion'):
        cmds+=['skip' if mode=='skip' else 'offer '+(mode[-1] if mode.startswith('offer') else '0')]
    if mode not in ('retain','discard','reject') and potion=='GamblersBrew':
        cmds+=['choose 0','confirm']
    if mode not in ('retain','discard','reject') and potion=='LiquidMemories':
        cmds+=['grid '+mode.split('row')[-1],'stop_after'] if mode.startswith('row') else ['follow']
    else:cmds+=['stop_after']
    cfg['commands']=cmds
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        fol=Path(tmp);rf=fol/'CurlRoom.java';wf=fol/'FixtureHand.java';peer=fol/'peer.py'
        rf.write_text(room());wf.write_text(original.witness())
        driver=other.peer().replace("elif mode=='unused':","""elif mode=='grid':
                if ui!='GRID' or 'choose' not in rights:continue
            elif mode in ('offer','skip'):
                if ui!='CARD_REWARD' or ('choose' if mode=='offer' else 'skip') not in rights:continue
            elif mode=='follow':
                if ui not in ('NONE','GRID') or (ui=='NONE' and 'end' not in rights):continue
            elif mode in ('potion','reject') and ui=='GRID':
                if 'potion' not in rights:continue
            elif mode=='unused':""")
        driver=driver.replace("if mode in ('stop','stop_after','reward'):","if mode in ('stop','stop_after','reward','follow'):")
        driver=driver.replace('print(cmd,flush=True)',"print(cmd.replace('grid ','choose ').replace('offer ','choose '),flush=True)")
        if event:
            driver=driver.replace("wp=root/'witness'","""choices=g.get('choice_list',[])
            last=dict(screen=ui,floor=g['floor'],choices=choices,rights=rights,have_witness=(root/'witness').exists())
            if (root/'witness').exists():last['raw']=json.loads((root/'witness').read_bytes())
            if ui=='EVENT' and 'choose' in rights and g['floor']==cfg['floor'] and choices in (['stomp','eat'],['fight']) and not (root/('entered_'+choices[0])).exists():
                (root/('entered_'+choices[0])).touch();print('choose 0',flush=True);continue
            wp=root/'witness'""")
        peer.write_text(driver)
        try:
            report=fixture.live.run(cfg['seed'],f'combat-selection-{i}-{j}-{mode}-{target}',[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java',
                fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java'],peer,prepare)
        except Exception as exc:
            source.files.write(file.with_name(file.name.replace('RETAIL','FAIL')),dict(spec=spec,error=str(exc),commands=cmds))
            print(*spec,'FAIL',str(exc)[-100:],flush=True);return
        report['peer']=source.files.sha(peer)
    report.pop('last',None);report.update(case=source.files.sha(path),cfg=cfg,spec=spec)
    source.files.write(file,report);print(*spec,report['status'],flush=True)

def jobs():
    specs=[]
    for path in sorted(source.HERE.glob('CASE_*.json')):
        c=source.files.read(path);i=c['index']
        for j,p in enumerate(c['menu']['belt']):
            if p is None:continue
            if p=='FairyPotion':specs.extend([(i,j,'reject',-1),(i,j,'discard',-1)]);continue
            targets=[k for k,m in enumerate(c['before']['rows']['rows']) if m['targetable']] if p in ('Weak Potion','FearPotion') else [-1]
            for t in targets:specs.append((i,j,'use',t))
            if i in (844,857,868,1955,2625,5767,6806,7623):specs.append((i,j,'discard',-1))
            if i in (868,1561,9673):specs.append((i,j,'marked',targets[0]))
    return specs
if __name__=='__main__':
    items=jobs()
    if sys.argv[1:]==['nativecost']:
        items=[(7427,0,'later_native_use',-1),(7427,0,'later_native_discard',-1),(7427,0,'native_use',-1),(3211,0,'native_use',-1)]
    elif sys.argv[1:]==['retain']:
        items=[(i,0,'retain',-1) for i in (1955,5767,6248,7623,844)]
    elif sys.argv[1:]==['later']:
        items=[(857,0,'use',0)]
        for path in sorted(source.HERE.glob('LATER_*.json')):
            c=source.files.read(path);targets=[j for j,m in enumerate(c['before']['rows']['rows']) if m['targetable']] if 'Fire Potion' in c['menu']['belt'] else [-1]
            items.extend([(c['index'],0,'later_use',t) for t in targets]+[(c['index'],0,'later_discard',-1)])
    elif sys.argv[1:]==['offers']:
        items=[]
        for path in sorted(source.HERE.glob('CASE_*.json')):
            c=source.files.read(path)
            for j,p in enumerate(c['menu']['belt']):
                if p in ('SkillPotion','PowerPotion','ColorlessPotion'):
                    items.extend((c['index'],j,m,-1) for m in ['offer1','offer2']+([] if p=='ColorlessPotion' else ['skip']))
                elif p=='LiquidMemories':
                    n=len(c['before']['piles'][1])+int(c['menu']['task']=='FORETHOUGHT')
                    items.extend((c['index'],j,'row'+str(k),-1) for k in range(n))
    elif sys.argv[1:]:items=[s for s in items if s[0] in set(map(int,sys.argv[1:]))]
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(run,items))
