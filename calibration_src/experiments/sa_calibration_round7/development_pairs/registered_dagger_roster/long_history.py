"""Compare 100 actual original addMonster operations with the unbounded identity record."""
from pathlib import Path
from tempfile import TemporaryDirectory
from ...deep_state.gremlin_leader.original import execute
from ...deep_state.reptomancer_seven import verify as seven
from .roster import Roster
from . import edition
from ... import campaign

def run():
    source=(seven.HERE/'RetailDaggerOrder.java').read_text()
    prefix=source[:source.index('        Body left=')]
    final=prefix+'''        int[] x={-250,-220,-20,180,210};
        Body[] current=new Body[5];
        int id=0;
        for(int s:new int[]{1,2,4}){
            current[s]=body(String.valueOf(id++),x[s]);g.monsters.add(current[s]);
        }
        int[] order={4,1,3,0};
        for(int n=0;n<100;n++){
            int slot=order[n%4];
            if(current[slot]!=null)current[slot].isDead=true;
            current[slot]=body(String.valueOf(id++),x[slot]);spawn(g,current[slot]);
        }
        for(AbstractMonster m:g.monsters)System.out.println("ROW "+m.id+" "+m.isDead);
    }
}
'''
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'RetailDaggerOrder.java';p.write_text(final)
        text=execute(p,'RetailDaggerOrder',('actions.common.SpawnMonsterAction','monsters.beyond.SnakeDagger'))
    rows=[(int(r.split()[1]),r.split()[2]=='true') for r in text.splitlines() if r.startswith('ROW ')]
    book=Roster((),(-1,)*5,(),0,0,'')
    for slot in (1,2,4):book=book.spawn(slot,25)
    for step in range(100):book=book.spawn((4,1,3,0)[step%4],25)
    assert rows==[(b.identity,b.identity!=book.heads[b.slot]) for b in book.bodies] and len(book.bounded)==64
    result=dict(original_jar=seven.RETAIL,object_count=len(rows),summons=100,ids_with_retired=rows,
        current_physical_positions=book.positions(),kernel_mirror_capacity=len(book.bounded),
        source='original SpawnMonsterAction insertion fixture; controlled repeated slot reuse')
    campaign.write(edition.HERE/'LONG_HISTORY.json',result)
    print('original object sequence',len(rows),'with current indices',book.positions())
if __name__=='__main__':run()
