"""Independent checks against the closed retail build, its shuffled saves and signed reference captures."""
from hashlib import sha256
from zipfile import ZipFile
import subprocess
from .history import HERE,ROOT,read,sha,dump
from experiments.common_relic193.pools import read_save,permutations,SAVES
from experiments.neow_rules_patch.verify import JAR,ARCHIVE,run_bytecode
from experiments.neow_maxhp193.archive import retail as maxhp_retail
from silent_env.native_compare import verify_capture_record

PREFIX='com.megacrit.cardcrawl.'
ALL=['relics.'+r for r in ['SnakeRing','HoveringKite','RunicPyramid','BirdFacedUrn','IceCream','PandorasBox','BlackStar','AbstractRelic']]
ALL+=['neow.NeowEvent#buttonEffect','neow.NeowReward#activate|update','characters.AbstractPlayer#loseRelic','rooms.AbstractRoom#spawnRelicAndObtain',
      'dungeons.AbstractDungeon#getCardWithoutRng|returnRandomCurse','helpers.CardLibrary#getCurse']

def instructions():
    run_bytecode();maxhp_retail()
    cmd=[JAR.parent/'jre/bin/java','-cp',str(ARCHIVE/'oracle_work/tools/classes')+':'+str(JAR.parent/'ModTheSpire.jar'),'DumpNativeBytecode',JAR]
    text=subprocess.check_output(cmd+[PREFIX+r for r in ALL],text=True)
    sections={c.splitlines()[0].removeprefix(PREFIX):c for c in text.split('CLASS ')[1:]}
    select=sections['neow.NeowEvent']
    assert select.index('250: INVOKEVIRTUAL '+PREFIX+'neow.NeowReward.activate()V') < select.index('336: INVOKEVIRTUAL '+PREFIX+'events.RoomEventDialog.updateDialogOption(') < select.index('420: INVOKEVIRTUAL '+PREFIX+'neow.NeowEvent.openMap()V')
    act=sections['neow.NeowReward'].split('METHOD activate()V')[1]
    for token in ['65: INVOKEVIRTUAL '+PREFIX+'characters.AbstractPlayer.loseGold(I)V','78: INVOKEVIRTUAL '+PREFIX+'characters.AbstractPlayer.decreaseMaxHealth(I)V',
                  '50: PUTFIELD '+PREFIX+'neow.NeowReward.cursed:Z','459: INVOKEVIRTUAL '+PREFIX+'characters.AbstractPlayer.loseRelic(', '481: INVOKESTATIC '+PREFIX+'dungeons.AbstractDungeon.returnRandomRelic(',
                  '484: INVOKEVIRTUAL '+PREFIX+'rooms.AbstractRoom.spawnRelicAndObtain(','799: INVOKEVIRTUAL '+PREFIX+'characters.AbstractPlayer.increaseMaxHp(IZ)V']:assert token in act,token
    assert '.AbstractRelic.onUnequip()V' in sections['characters.AbstractPlayer']
    base=sections['relics.AbstractRelic']
    for name in ('onEquip','onUnequip'):assert 'METHOD '+name+'()V\n0: RETURN' in base
    assert __import__('re').search(r'ICONST_M1\n\d+: PUTFIELD com.megacrit.cardcrawl.relics.AbstractRelic.counter:I',base)
    for name in ('SnakeRing','HoveringKite','RunicPyramid','BirdFacedUrn','IceCream','BlackStar'):
        section=sections['relics.'+name]
        for hook in ('onEquip(','onUnequip(','obtain(','instantObtain(','update('):assert 'METHOD '+hook not in section
        assert '.counter:I' not in section
    assert '15: ICONST_0\n16: PUTFIELD '+PREFIX+'relics.HoveringKite.triggeredThisTurn:Z' in sections['relics.HoveringKite']
    r=sections['relics.PandorasBox']
    assert 'METHOD onEquip()V' in r and 'METHOD update()V' in r and 'CardGroup.group:' in r and 'openConfirmationGrid(' in r and 'STARTER_STRIKE:' in r and 'STARTER_DEFEND:' in r
    curse=sections['neow.NeowReward'].split('METHOD activate()V')[0]
    assert 'topLevelEffects' in curse and '.getCardWithoutRng(' in curse and 'ShowCardAndObtainEffect.<init>' in curse
    with ZipFile(JAR) as z: hashes={n:sha256(z.read((PREFIX+n).replace('.','/')+'.class')).hexdigest() for n in sections}
    return text,dict(classes=hashes,game_sha=sha(JAR),same_inherited_immediate_behavior=['BlackStar','RunicPyramid','HoveringKite','IceCream','BirdFacedUrn'],
                     harmful_hp_check='59/66 minus 6 maximum -> 59/60',gold_hp_check='59/66 and 99 gold -> 71/78 and 0 gold',
                     curse_card_acquisition='NeowReward.update enqueues ShowCardAndObtainEffect',box='custom onEquip AND update')

def independent_pools():
    recovered=[read_save(n) for n in SAVES]
    target={9:(4,'HoveringKite'),24:(2,'Ice Cream'),30:(2,'Bird Faced Urn'),60:(4,"Pandora's Box"),61:(4,'Runic Pyramid')}
    roll=permutations(sorted(set(target)|{n for n,_,_ in recovered}))
    canonical=None
    for n,pools,r in recovered:
        before=[[val for _,val in sorted(zip(order,data,strict=True))] for order,data in zip(roll[n],pools,strict=True)]
        assert canonical is None or canonical==before
        canonical=before
    for seed,(tier,name) in target.items():assert canonical[tier][roll[seed][tier][0]]==name
    return dict(source=[r for _,_,r in recovered],chosen={str(s):name for s,(tier,name) in target.items()})

def trace_reference():
    history=read(HERE/'HISTORY.json')
    refs=[]
    for seed,kind,selected in [(6,'Black Star','exchange'),(25,None,'maxhp'),(36,'Nunchaku','common_relic')]:
        hit=next(x for x in history['chosen'] if x['seed']==seed and (kind is None and x['chosen'].strip().lower().startswith('max hp') or kind is not None and x['observed'][1]['relics'][-1][0]==kind))
        p=ROOT.parent/hit['source']; assert sha(p)==hit['sha']
        nfile=next((p.parents[3]/'native_oracle').glob('*/native_oracle.jsonl'))
        bridges={r['sequence']:r for r in map(__import__('json').loads,p.open())}; captures={r['seq']:r for r in map(__import__('json').loads,nfile.open())}
        steps=[]
        for item in hit['observed'][:3]:
            s=item['seq'];b=bridges[s];n=captures[item['native']]
            parsed=verify_capture_record(n,bridge_row=b,scope=dict(native_session=n['session'],native_after_sequence=0,native_through_sequence=n['seq'],bridge_session=b['session'],bridge_sequence=s))
            assert parsed.evidence['capture_id']==item['capture'] and b['raw_hash']==item['raw_hash']
            steps.append(dict(capture=item['capture'],raw_hash=item['raw_hash'],screen=item['screen'],choices=len(item['options']),amount=[item['hp'],item['max_hp'],item['gold']],relics=item['relics']))
        assert [r['screen'] for r in steps]==['EVENT','EVENT','MAP'] and steps[1]['choices']==1 and hit['observed'][1]['options']==['leave']
        refs.append(dict(kind=selected,seed=seed,path=hit['source'],original_pair_sha=sha(nfile),steps=steps))
    return refs
if __name__=='__main__':
    text,r= instructions();(HERE/'RETAIL_METHODS.txt').write_text(text)
    dump(HERE/'EVIDENCE.json',dict(rules=r,independent_draws=independent_pools(),comparison_fixtures=trace_reference()))
