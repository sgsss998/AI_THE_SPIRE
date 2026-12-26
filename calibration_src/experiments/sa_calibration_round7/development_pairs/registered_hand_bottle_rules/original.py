"""Restore a captured physical inventory, then let the retail engine execute each input."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from ..registered_setup_optional import original as fixture
from .source import HERE,campaign


def room():
    t=fixture.room()
    t=t.replace('case "THIEVERY":','''
        case "MODE_SHIFT":return new ModeShiftPower(owner,amount);
        case "SHARP_HIDE":return new SharpHidePower(owner,amount);
        case "DEXTERITY":return new DexterityPower(owner,amount);
        case "INFINITE_BLADES":return new InfiniteBladesPower(owner,amount);
        case "ACCURACY":return new AccuracyPower(owner,amount);
        case "NOXIOUS_FUMES":return new NoxiousFumesPower(owner,amount);
        case "CORPSE_EXPLOSION":AbstractPower cp=new CorpseExplosionPower(owner);cp.amount=amount;return cp;
        case "POISON":return new PoisonPower(owner,AbstractDungeon.player,amount);
        case "THIEVERY":''')
    t=t.replace('case "RED_LOUSE":','case "HEXAGHOST":return new Hexaghost();case "THE_GUARDIAN":return new TheGuardian();case "RED_LOUSE":')
    t=t.replace('node.room=new MonsterRoom();','''if(plan.get("room").getAsString().equals("BOSS")){
            AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add(plan.get("boss").getAsString());
            AbstractDungeon.bossKey=plan.get("boss").getAsString();node.room=new MonsterRoomBoss();
            }else node.room=new MonsterRoom();''')
    return t


def witness():
    s=fixture.witness()
    s=s.replace('out.add("enemies",enemies);','out.add("enemies",enemies);out.addProperty("room",r.getClass().getSimpleName());out.addProperty("hp",p.currentHealth);out.addProperty("max_hp",p.maxHealth);out.addProperty("block",p.currentBlock);out.addProperty("energy",com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount);')
    return s.replace('e.addProperty("id",m.id);','e.addProperty("id",m.id);e.addProperty("enemy_type",m.type.name());e.addProperty("block",m.currentBlock);')


def inputs(c,branch):
    b=c['before']
    inv={name:key for key,name in fixture.exits.REL.items()}
    native=fixture.exits.paired.native_relic
    pp=b['player']
    cards=lambda pile:[[b['names'][r[0]-1],*r[1:]] for r in pile]
    actors=b['rows']['rows']
    i=c['index']
    pots=c['menu']['belt']
    play=fixture.exits.command(c['action'])
    slot=next((n for n,p in enumerate(pots) if p=='SmokeBomb'),None)
    cmds=[play]
    if branch=='retained':
        cmds+=['reject potion use '+str(slot),'choose 0','reject potion use '+str(slot),'confirm','stop']
    elif branch=='dropped':
        cmds+=['potion discard '+str(slot),'choose 0','confirm','stop']
    elif branch=='afterpick':
        cmds+=['choose 0','potion discard '+str(slot),'undo','choose 0','confirm','stop']
    elif branch=='escaped':
        # Same original cards/HP/belt; the ordinary-control opponent and room are varied together.
        actors=[dict(actors[0],id='RED_LOUSE',powers={})]
        cmds+=['potion use '+str(slot),'reward']
    else:raise ValueError(branch)
    held=[[{'Duvu Doll':'Du-Vu Doll'}.get(native(inv[k]),native(inv[k])),int(n)-1] for k,n in b['relics']]
    return dict(index=i,seed=c['job']['seed'],floor=c['menu']['floor'],actors=actors,stats=b['cash_hp'],held=held,
        room='MONSTER' if branch=='escaped' else 'BOSS',boss='The Guardian' if actors[0]['id']=='THE_GUARDIAN' else 'Hexaghost',
        belt=pots,piles=[cards(p) for p in b['piles'][:3]],exhaust=cards(b['exhaust']),
        energy=int(pp.get('energy',0)),block=int(pp.get('block',0)),turn=int(pp.get('turn',0))+1,
        powers={k[7:].upper():int(v) for k,v in pp.items() if k.startswith('status_')},commands=cmds)


def run(idx,branch):
    path=HERE/f'CASE_{idx}.json'
    cfg=inputs(campaign.read(path),branch)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    peer=HERE/'peer.py'
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);room_file=folder/'CurlRoom.java';observer=folder/'FixtureHand.java'
        room_file.write_text(room());observer.write_text(witness())
        classes=[room_file,observer,fixture.exits.source.HERE/'PriorCasualty.java',fixture.hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java']
        result=fixture.live.run(cfg['seed'],f'hand-bottle-{idx}-{branch}',classes,peer,prepare)
    result.pop('last',None)
    result.update(cfg=cfg,branch=branch,case=campaign.sha(path),peer=campaign.sha(peer))
    campaign.write(HERE/f'RETAIL_{idx}_{branch}.json',result)
    print(idx,branch,[(r['command'],r['screen'],r['inventory'][0][:3]) for r in result['rows']],flush=True)


if __name__=='__main__':
    for arg in sys.argv[1:]:
        idx,branch=arg.split(':')
        run(int(idx),branch)
