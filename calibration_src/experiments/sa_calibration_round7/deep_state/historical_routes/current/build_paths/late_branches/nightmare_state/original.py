"""Use the same original game to play a copied 40-damage or 400-damage dagger into the revived boss."""
from pathlib import Path
from tempfile import TemporaryDirectory
from argparse import ArgumentParser
from ....awakened.retail import run as vanilla

HERE=Path(__file__).resolve().parent
def native(damage,mixed=False):
    out=HERE/('VANILLA_'+('MIXED_' if mixed else '')+str(damage)+'.json.gz')
    if out.exists():return
    if damage not in (40,400):raise ValueError(damage)
    with TemporaryDirectory() as folder:
        folder=Path(folder)
        java=(HERE.parent/'FixtureAwakened.java').read_text()
        before='CardLibrary.getCopy("RitualDagger",0,400)'
        assert java.count(before)==1
        weak=40 if mixed else damage
        java=java.replace(before,f'CardLibrary.getCopy("RitualDagger",0,i==3 ? {weak} : 400)')
        (folder/'FixtureAwakened.java').write_text(java)
        script=(HERE.parent/'peer.py').read_text()
        if mixed and damage==400:
            assert script.count("str(targets[-1])")==1
            script=script.replace("str(targets[-1])","str(targets[0])")
        mark="            if g.get('floor')!=50 or len(m)!=3:continue"
        assert script.count(mark)==1
        script=script.replace(mark,"""            if len(rows)==10:
                if (EXPECTED_HP==0 and g.get('room_phase')=='COMPLETE' and g.get('screen_type')=='COMPLETE') or g.get('floor')==51 or (len(m)==3 and m[2]['current_hp']==EXPECTED_HP and
                        (g['screen_type']=='COMPLETE' or 'end' in commands or 'proceed' in commands)):
                    rows.append(dict(command=None,snapshot=s));save('settled');return
                continue
""".replace('EXPECTED_HP',str(max(0,320-damage)))+'\n'+mark)
        mark="                rows.append(dict(command=None,snapshot=s));save('settled');return\n            rows.append(dict(command=cmd"
        assert script.count(mark)==1
        script=script.replace(mark,"""                old_ids={k['uuid'] for old in rows for k in old['snapshot']['game_state']['deck']}
                copies=[(j,k) for j,k in enumerate(c['hand']) if k['id']=='RitualDagger' and k['uuid'] not in old_ids]
                if len(copies)!=3 or any(k.get('misc')!=EXPECTED for j,k in copies):continue
                j,k=copies[0]
                if not k['is_playable']:continue
                cmd=f'play {j+1} 2'
            rows.append(dict(command=cmd""".replace('EXPECTED',str(damage)))
        (folder/'peer.py').write_text(script)
        vanilla.HERE=folder;vanilla.run(out)

if __name__=='__main__':
    ap=ArgumentParser();ap.add_argument('damage',type=int,nargs='*',default=[40,400])
    ap.add_argument('--mixed',action='store_true')
    ns=ap.parse_args()
    for v in ns.damage:native(v,ns.mixed)
