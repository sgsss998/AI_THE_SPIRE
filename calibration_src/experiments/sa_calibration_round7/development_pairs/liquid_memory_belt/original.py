from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from ...deep_state.historical_routes.current.awakened.retail import run as offscreen

HERE=Path(__file__).resolve().parent
def capture(kind,behavior):
    path=HERE/(kind+'-'+behavior+'.json.gz')
    if path.exists():return
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        fixture=(HERE/'FixtureAwakened.java').read_text().replace('potions.ExplosivePotion()',f'potions.{kind}()')
        if behavior=='lethal':
            fixture=fixture.replace('p.masterDeck.clear();','new com.megacrit.cardcrawl.relics.NeowsLament().instantObtain(p,p.relics.size(),true);\n        p.masterDeck.clear();')
        (folder/'FixtureAwakened.java').write_text(fixture)
        peer=(HERE/'peer.py').read_text().replace("CHOICE='use'","CHOICE="+repr('use' if behavior=='lethal' else behavior)).replace("KIND='ExplosivePotion'","KIND="+repr(kind))
        (folder/'peer.py').write_text(peer)
        offscreen.HERE=folder;offscreen.run(path)
if __name__=='__main__':
    p=ArgumentParser();p.add_argument('kind');p.add_argument('behavior');a=p.parse_args();capture(a.kind,a.behavior)
