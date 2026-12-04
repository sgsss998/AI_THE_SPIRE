from . import source,smith_edition
from ..registered_dagger_roster import integration

def run(p,destination=None):
    d=source.files.read(p);i,slot,preview=d['spec'];c=source.files.read(source.HERE/f'CASE_{i}.json');assert d['source_case']==source.files.sha(source.HERE/f'CASE_{i}.json')
    e,s,f=source.old.hand.replay(smith_edition,c['job'],c['prefix'][:-1]);output=[];chosen=None
    for k,row in enumerate(d['rows']):
        rights=source.old.hand.legal(f);assert not f.action_gaps and f.policy_mask==f.supported_actions,(row.get('target'),f.page,f.action_gaps)
        assert [source.old.POTIONS.get(x,'Potion Slot') for x in f.state.vector[17:19]]==[z[0] for z in row['belt']]
        assert tuple(row[v] for v in ('hp','max_hp','gold'))==f.state.vector[:3]
        if k==len(d['rows'])-1:break
        op=row['target'];raw=f.state.vector
        if row['screen']=='GRID':
            assert [203+j for j in row['shown']]==list(raw[2684:2684+len(row['shown'])]);assert (172 in rights)==row['confirm'] and 173 in rights
            for j,potion in enumerate(row['belt']):assert bool(105+j in rights)==potion[2] and bool(70+j in rights)==potion[1]
            if row['confirm']:assert e._r7_picker.positions[e._r7_picker.selected]==chosen
            assert not row['selected']  # upgrades use the original hover/preview before the final commitment
        if op=='smith':a=c['prefix'][-1]
        elif op in ('back','undo'):a=173
        elif op=='confirm':a=172
        elif op.startswith('slot'):
            a=110+int(op[4:])%len(row['shown']);chosen=row['chosen_position']
        elif op.startswith('reject '):
            missing=70+int(op.split()[1]);assert missing not in rights
            try:s.step(missing,frame_id=f.frame_id,action_version=f.action_version)
            except (ValueError,RuntimeError):pass
            else:raise AssertionError('Inactive potion drunk at a campfire')
            a=None
        else:a=105+int(op.split()[2])
        output.append(dict(actual=op,menu=rights));
        if a is not None:f=source.old.hand.step(s,f,a)
    final=source.noncombat(e._raw)['deck'];names=e._source._backend.CARD_IDS;assert [[names[k-1],u] for k,u in final]==[z[1:] for z in d['rows'][-1]['deck']]
    source.files.write((destination or source.HERE)/p.name.replace('SMITH_','PAIRED_SMITH_'),dict(original=source.files.sha(p),signature=smith_edition.interface_signature().state_sha256,rows=output,physical_deck=final))
if __name__=='__main__':
    for p in sorted(source.HERE.glob('SMITH_*.json')):run(p);print(p.name,'OK',flush=True)
