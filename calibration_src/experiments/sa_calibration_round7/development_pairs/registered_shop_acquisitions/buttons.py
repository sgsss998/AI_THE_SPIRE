"""Deliver Escape to the visible Return button in the original game and exercise the merchant afterwards."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import sys
from .original import source, HERE, bind

BUTTONS = """
        com.megacrit.cardcrawl.ui.buttons.CancelButton back=AbstractDungeon.overlayMenu.cancelButton;
        com.megacrit.cardcrawl.ui.buttons.ProceedButton go=AbstractDungeon.overlayMenu.proceedButton;
        facts.addProperty("screen",AbstractDungeon.screen.name());
        facts.addProperty("previous",AbstractDungeon.previousScreen==null?"":AbstractDungeon.previousScreen.name());
        facts.addProperty("back_visible",!back.isHidden);facts.addProperty("forward_visible",!field(go.getClass(),"isHidden").getBoolean(go));
        facts.addProperty("back_x",back.hb.cX/Settings.scale);facts.addProperty("back_y",(Settings.HEIGHT-back.hb.cY)/Settings.scale);
"""
ACTIONS = """            if len(rows)>=2:
                bought=cfg['plan'][1].split(':',1)[1]
                if bought not in dict(state['relics']):continue
                if len(rows)==2:
                    if page!='COMBAT_REWARD' or facts['screen']!=page or not facts['back_visible'] :continue
                    (root/'press_escape').write_bytes(b'1');cmd='state';label='visible_return'
                elif not (root/'escape_delivered').exists():continue
                elif page=='SHOP_ROOM' and rows[-1]['label']=='visible_return':
                    if 'shop' not in choices:continue
                    cmd='choose '+str(choices.index('shop'));label='reopen_merchant'
                elif page=='SHOP_SCREEN' and rows[-1]['label'] in ('visible_return','reopen_merchant'):
                    if facts['screen']!='SHOP':continue
                    items=[item for item in state['shop']['cards'] if item['price']<=state['gold'] and choices.count(item['name'].lower())==1]
                    if not items:
                        rows.append(dict(state,label='verified_shelf'));return save('settled')
                    item=min(items,key=lambda item:item['price'])
                    cmd='choose '+str(choices.index(item['name'].lower()));label='buy_again'
                elif page=='SHOP_SCREEN' and rows[-1]['label']=='buy_again':
                    if state['gold']>=rows[-1]['gold'] or len(state['deck'])<=len(rows[-1]['deck']):continue
                    rows.append(dict(state,label='paid_again'));return save('settled')
                else:continue
                rows.append(dict(state,label=label,cmd=cmd));previous=state;save('running');print(cmd,flush=True)
                deadline=time.monotonic()+50;continue
"""

def run(idx):
    def record(seed,label,java,peer,prepare):
        marker='        String text=new Gson().toJson(facts);'
        assert len(java)==1 and java[0].read_text().count(marker)==1
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            fixture=folder/'ShardShop.java'
            fixture.write_text(java[0].read_text().replace(marker,BUTTONS+marker))
            code=peer.read_text().replace("page not in ('SHOP_SCREEN','SHOP_ROOM')",
                                          "page not in ('SHOP_SCREEN','SHOP_ROOM','COMBAT_REWARD','MAP')")
            marker="            if state==previous:continue"
            assert code.count(marker)==1
            driver=folder/'peer.py';driver.write_text(code.replace(marker,ACTIONS+marker))
            result=source.live.run(seed,label+'-visible-return',[fixture,HERE/'ReturnInput.java'],driver,prepare)
            result['control_driver']=source.files.sha(driver)
            return result
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);(folder/'Inventory.inc').write_bytes((source.HERE/'Inventory.inc').read_bytes())
        bind(source.run,HERE=folder,live=SimpleNamespace(run=record))(idx,9)
        path=folder/f'RETAIL_{idx:04}_slot9.json.gz'
        doc=json.load(gzip.open(path))
        assert doc['status']=='settled'
        (HERE/f'VISIBLE_RETURN_{idx:04}.json.gz').write_bytes(path.read_bytes())
        print(idx,[(r['page'],r['label'],r['gold']) for r in doc['rows']],flush=True)

if __name__=='__main__':
    for index in map(int,sys.argv[1:]):
        run(index)
