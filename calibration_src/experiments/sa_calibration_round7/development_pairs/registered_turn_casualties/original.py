"""Let the original engine process the opponent turn, poison, relics and all subsequent draws."""
from pathlib import Path
from types import SimpleNamespace
import json,sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ordinary_lethal import original as direct
from .fields import HERE
MOVES=dict(direct.MOVES,SPIKE_SLIME_M_LICK='FRAIL_LICK',EXPLODER_SLAM='ATTACK',SPIKER_SPIKE='BUFF_THORNS')
def fixture():
    s=direct.room()
    powers={'INTANGIBLE':'new IntangiblePlayerPower(owner,amount)','WRAITH_FORM':'new WraithFormPower(owner,amount)','BLUR':'new BlurPower(owner,amount)','MAYHEM':'new MayhemPower(owner,amount)'}
    s=s.replace('case "THIEVERY":',''.join('case "'+k+'":return '+v+';' for k,v in powers.items() if 'case "'+k+'":' not in s)+'case "THIEVERY":')
    s=s.replace('case "BLUE_SLAVER":','case "SPIKER":return new com.megacrit.cardcrawl.monsters.beyond.Spiker(offset,0);case "EXPLODER":return new com.megacrit.cardcrawl.monsters.beyond.Exploder(offset,0);case "BLUE_SLAVER":')
    return s.replace('p.hand.refreshHandLayout();','''p.energy.energyMaster=plan.get("energy_master").getAsInt();
        for(int i=0;i<actors.size();i++){
            AbstractMonster m=room.monsters.monsters.get(i);JsonObject a=actors.get(i).getAsJsonObject();
            String field=a.get("actor_counter").getAsString();
            if(!field.isEmpty()){
                java.lang.reflect.Field counter=m.getClass().getDeclaredField(field);counter.setAccessible(true);counter.setInt(m,a.get("misc").getAsInt());
            }
            m.moveHistory.clear();
            for(JsonElement z:a.getAsJsonArray("recent_moves")){
                java.lang.reflect.Field move=m.getClass().getDeclaredField(z.getAsString());move.setAccessible(true);m.moveHistory.add(move.getByte(null));
            }
        }
        p.hand.refreshHandLayout();''')
def run(spec):
    num,*modes=spec.split('/');i=int(num);mode=modes[0] if modes else 'present';record={}
    path=direct.capture.HERE/f'CASE_{i}.json';data=direct.survey.d.read(path)
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            opts=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_text());cfg['commands'][0]='end'
            if mode=='no_horn':cfg['held']=[x for x in cfg['held'] if x[0]!='Gremlin Horn']
            for a,h in zip(cfg['actors'],data['before']['hidden']['rows']):
                a['actor_counter']={'GREMLIN_WIZARD':'currentCharge','SPIKER':'thornsCount'}.get(a['id'],'')
                a['recent_moves']=[MOVES[k] for k in [h['last_name'],h['move_name']] if k!='INVALID']
            cfg['energy_master']=3+('FUSION_HAMMER' in dict(data['before']['relics']))
            record.update(cfg);p.write_text(json.dumps(cfg));return opts
        return direct.old.previous.live.run(seed,'turn-casualties-'+spec.replace('/','-'),classes,peer,setup)
    def save(p,obj):
        obj['setup']=record;direct.survey.d.write(HERE/p.name,obj)
    dh=SimpleNamespace(**dict(vars(direct.old.previous),live=SimpleNamespace(run=native)))
    old=SimpleNamespace(**dict(vars(direct.old),previous=dh))
    db=SimpleNamespace(**dict(vars(direct.survey.d),write=save))
    survey=SimpleNamespace(**dict(vars(direct.survey),d=db))
    bind(direct.run,old=old,survey=survey,room=fixture,MOVES=MOVES)(spec)
if __name__=='__main__':
    for x in sys.argv[1:]:run(x)
