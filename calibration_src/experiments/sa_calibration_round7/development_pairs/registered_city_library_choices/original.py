"""Ask the installed Library to generate and award the real book and retain the identity of the already bottled card."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from ..registered_library_effects import original as previous
from ..registered_elite_generation.original import replace
from .source import HERE,files

PLANS={'last':['read','reject-cancel','pick19','leave'],
       'discard':['read','use0','drop0','pick0','leave'],
       'middle':['read','pick9','leave']}

def java():
    code=(previous.baseline.HERE/'LibraryPosition.java').read_text()
    marker='    @SpirePatch(clz=CardCrawlGame.class,method="update")'
    code=replace(code,marker,'''    static int originalSize;
    static void bottle(String label) throws Exception {
        Path target=plan.resolveSibling(label);if(Files.exists(target))return;
        AbstractPlayer p=AbstractDungeon.player;
        for(AbstractRelic r:p.relics){
            if(!(r instanceof BottledFlame))continue;
            AbstractCard bound=((BottledFlame)r).card;
            JsonObject evidence=new JsonObject();
            evidence.addProperty("bound_card",bound.cardID);evidence.addProperty("bound_uuid",bound.uuid.toString());
            evidence.addProperty("bound_index",p.masterDeck.group.indexOf(bound));
            JsonArray flags=new JsonArray();
            for(int i=0;i<p.masterDeck.group.size();i++)if(p.masterDeck.group.get(i).inBottleFlame)flags.add(new JsonPrimitive(i));
            evidence.add("flagged",flags);evidence.addProperty("deck_size",p.masterDeck.size());
            Files.write(target,evidence.toString().getBytes("UTF-8"));
        }
    }
'''+marker)
    code=replace(code,'            if(plan==null || captured', '''            if(plan!=null && captured && AbstractDungeon.player!=null && AbstractDungeon.player.masterDeck.size()==originalSize+1)bottle("bottle_after");
            if(plan==null || captured''')
    code=replace(code,'JsonObject out=new JsonObject();JsonArray words=', '''originalSize=AbstractDungeon.player.masterDeck.size();bottle("bottle_grid");
            JsonObject out=new JsonObject();JsonArray words=''')
    return code

def run(branch):
    path=HERE/'SOURCE_3934.json';case=files.read(path)
    assert len(case['refs'])==1
    cfg={k:case[k] for k in ('stats','keys','deck','held','belt')}
    cfg.update(seed=str(case['job']['seed']),rng=list(map(str,case['rng'])),refs=[case['refs'][0],0,0],script=PLANS[branch])
    def setup(folder,display):
        (folder/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.library='+str(folder/'plan')]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);j=root/'LibraryPosition.java';j.write_text(java())
        p=root/'peer.py'
        controller=(previous.baseline.HERE/'peer.py').read_text()
        controller=replace(controller,'status=status,error=why,rows=rows,rejected=rejected,',"""status=status,error=why,rows=rows,rejected=rejected,
            bottles={label:json.loads((root/label).read_bytes()) for label in ('bottle_grid','bottle_after') if (root/label).exists()},""")
        p.write_text(controller)
        proof=previous.live.run(case['job']['seed'],'library-bottle-3934-'+branch,[j],p,setup)
        proof.update(start=files.sha(path),peer=files.sha(p),fixture=files.sha(j),script=cfg['script'],case=3934)
    assert proof['status']=='settled' and set(proof['bottles'])=={'bottle_grid','bottle_after'}
    files.write(HERE/f'ORIGINAL_3934_{branch}.json',proof)
    print(branch,proof['bottles'],len(proof['rows']),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
