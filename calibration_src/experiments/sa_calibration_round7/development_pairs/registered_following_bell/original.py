"""The original boss chest draws its physical relics; restore and independently read the previously bottled skill."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_boss_bell_gifts import original as base
from .source import HERE,files

def java():
    text=base.replace(base.java(),'        JsonArray keys=cfg.getAsJsonArray','''        for(JsonElement item:cfg.getAsJsonArray("bottled")){
            int j=item.getAsInt();com.megacrit.cardcrawl.cards.AbstractCard card=p.masterDeck.group.get(j);
            if(card.type!=com.megacrit.cardcrawl.cards.AbstractCard.CardType.SKILL)throw new IllegalStateException("Wrong stored skill");
            com.megacrit.cardcrawl.relics.BottledLightning holder=(com.megacrit.cardcrawl.relics.BottledLightning)p.getRelic("Bottled Lightning");
            card.inBottleLightning=true;holder.card=card;
        }
        JsonArray keys=cfg.getAsJsonArray''')
    return base.replace(text,'            out.add("owned",relics','''            JsonArray bound=new JsonArray();
            for(int j=0;j<AbstractDungeon.player.masterDeck.size();j++){
                com.megacrit.cardcrawl.cards.AbstractCard card=AbstractDungeon.player.masterDeck.group.get(j);
                if(card.inBottleLightning){com.megacrit.cardcrawl.relics.BottledLightning holder=(com.megacrit.cardcrawl.relics.BottledLightning)AbstractDungeon.player.getRelic("Bottled Lightning");
                    if(holder==null || holder.card!=card)throw new IllegalStateException("Detached bottled skill");bound.add(j);}}
            out.add("bottled",bound);
            out.add("owned",relics''')

def run(i,plan):
    path=HERE/f'INPUT_{i}.json';d=files.read(path)
    order=[2,0,1] if plan=='all' else []
    discard='curse' if plan=='skip' and i==2267 else ''
    def setup(root,display):
        cfg=dict(d['opening'],display=display,seed=d['job']['seed'],order=order,warn=plan=='skip',drop_stage=discard)
        (root/'plan').write_text(json.dumps(cfg))
        return ['-Dr7.bell='+str(root)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);fixture=folder/'BellRoom.java';fixture.write_text(java())
        controller=folder/'peer.py';controller.write_text(base.replace(base.peer(),"misc=obj['misc']","misc=obj['misc'],bottled=obj['bottled']"))
        out=base.base.live.run(d['job']['seed'],f'following-bell-{i}-{plan}',[fixture],controller,setup)
        out.update(input=files.sha(path),fixture=files.sha(fixture),controller=files.sha(controller),order=order)
    out.pop('last',None)
    files.write(HERE/f'ORIGINAL_{i}_{plan}.json',out)
    print(i,plan,out['status'],len(out['rows']),flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        for p in ('all','skip'):run(i,p)
