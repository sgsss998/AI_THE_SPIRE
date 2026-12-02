from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from . import other,original,source
from ..registered_setup_optional import original as fixture

def run(idx,seq):
    p=source.HERE/f'CASE_{idx}.json';cfg=other.inputs(source.campaign.read(p),0,'use')
    cfg['commands']=cfg['commands'][:-1]+list(seq)+(['stop_after'] if idx==524 else ['stop'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    label='_'.join(x.replace(' ','') for x in seq)
    with TemporaryDirectory() as tmp:
        t=Path(tmp);rf=t/'CurlRoom.java';wf=t/'FixtureHand.java';peer=t/'peer.py'
        rf.write_text(other.room())
        witness=original.witness().replace('out.add("enemies",enemies);','''out.add("enemies",enemies);JsonArray grid=new JsonArray();
            if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.GRID)for(AbstractCard c:AbstractDungeon.gridSelectScreen.selectedCards)grid.add(c.uuid.toString());
            out.add("selected_grid",grid);''')
        wf.write_text(witness)
        driver=other.peer().replace("""elif mode=='unused':""","""elif mode in ('pick','skip'):
                if ui!='CARD_REWARD' or ('choose' if mode=='pick' else 'skip') not in rights:continue
            elif mode=='grid':
                if ui!='GRID' or 'choose' not in rights:continue
            elif mode=='unused':""").replace("""print(cmd,flush=True)""","""print(cmd.replace('grid ','choose ').replace('pick ','choose '),flush=True)""")
        if idx==524:
            driver=driver.replace("previous=None\n    buf", "await_delay=False\n    previous=None\n    buf")
            driver=driver.replace("while time.monotonic()<deadline:", """while time.monotonic()<deadline:
        if await_delay:
            elapsed=root/'delay_elapsed'
            if elapsed.exists():
                elapsed.unlink();await_delay=False;previous=None
            else:
                time.sleep(.025)
                continue""")
            driver=driver.replace("if mode=='stop_after':", """if mode in ('delay','landpick'):
                if ui!='GRID':continue
            elif mode=='stop_after':""")
            driver=driver.replace("rows.append(dict(last,command=cmd))","rows.append(dict(last,command=cmd,souls=json.loads((root/'soul_state').read_bytes()) if (root/'soul_state').exists() else None))")
            driver=driver.replace("if mode in ('undo','replace'):", """if mode in ('delay','landpick'):
                (root/'delay_request').write_text(('choose ' if mode=='landpick' else '')+cmd.split()[1]);await_delay=True
            elif mode in ('undo','replace'):""")
            driver=driver.replace("dict(status=status,rows=rows,errors=errors,last=last)","dict(status=status,rows=rows,errors=errors,last=last,trace=[json.loads(t) for t in (root/'bark_trace').read_text().splitlines()] if (root/'bark_trace').exists() else [],souls=[json.loads(t) for t in (root/'soul_history').read_text().splitlines()] if (root/'soul_history').exists() else [],timed_pick=json.loads((root/'timed_pick').read_text()) if (root/'timed_pick').exists() else None)")
        peer.write_text(driver)
        real=fixture.live.run(cfg['seed'],f'bottle-grid-{idx}-{label}',[rf,wf,fixture.exits.source.HERE/'PriorCasualty.java']+([source.HERE/'bark/BarkTrace.java',source.HERE/'bark/SoulWatch.java'] if idx==524 else []),peer,prepare)
        real['peer']=source.campaign.sha(peer)
    real.pop('last',None);real.update(cfg=cfg,case=source.campaign.sha(p))
    source.campaign.write((source.HERE/'bark' if idx==524 else source.HERE)/f'GRID_{idx}_{label}.json',real)
    print(label,[(r['command'],r['screen'],r['witness']['selected_grid']) for r in real['rows']],flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:
        if ':' in item:
            index,arg=item.split(':');run(int(index),['skip' if arg=='skip' else 'pick '+arg])
        else:run(524,[('delay '+x[1:]) if x.startswith('w') else ('play 4 0' if x=='attack' else ('landpick '+x[1:] if x.startswith('p') else 'grid '+x)) for x in item.split(',')])
