"""Restore the original second-act card-upgrade chance before opening the reconstructed City shop."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import shutil
import sys
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from . import original, branches, claim, streams
from .cauldron_pairs import HERE,source
from .original import bind

def chance():
    key='initializeLevelSpecificChances()V'
    city=dump(('dungeons.TheCity','dungeons.Exordium'))
    rules=city['dungeons.TheCity'][key];first=city['dungeons.Exordium'][key]
    assert source.files.sha(JAR)==RETAIL
    branch=next(i for i,x in enumerate(rules) if 'BIPUSH 12' in x)
    assert 'ascensionLevel' in rules[branch-1] and 'IF_ICMPLT' in rules[branch+1]
    assert rules[branch+2].endswith('LDC 0.125') and 'cardUpgradedChance' in rules[branch+3]
    assert any(x.endswith('FCONST_0') and 'cardUpgradedChance' in first[j+1] for j,x in enumerate(first[:-1]))
    return rules[branch+2].split()[-1]

def configured():
    probability=chance()
    base=original.source
    def original_city(seed,label,java,peer,prepare):
        with TemporaryDirectory() as temp:
            target=Path(temp)/'ShardShop.java';code=java[0].read_text()
            key='AbstractDungeon.actNum=stats.get(4).getAsInt();'
            assert code.count(key)==1 and code.count('static String last=')==1
            code=code.replace('static String last=','static float chanceBefore; static String last=')
            setup='''if(AbstractDungeon.ascensionLevel!=20 || AbstractDungeon.actNum!=2) throw new IllegalStateException("Expected second-act A20 shop");
            java.lang.reflect.Field chance=field(AbstractDungeon.class,"cardUpgradedChance");
            chanceBefore=chance.getFloat(null);chance.setFloat(null,CHANCEf);'''
            code=code.replace(key,key+'\n            '+setup.replace('CHANCE',probability))
            hook='String text=new Gson().toJson(facts);';assert code.count(hook)==1
            code=code.replace(hook,'facts.addProperty("upgrade_chance_before",chanceBefore);facts.addProperty("upgrade_chance",field(AbstractDungeon.class,"cardUpgradedChance").getFloat(null));'+hook)
            target.write_text(code)
            return base.live.run(seed,label+'-city-chance',[target,*java[1:]],peer,prepare)
    proxy=SimpleNamespace(**dict(vars(base),live=SimpleNamespace(run=original_city)))
    return proxy,probability

def run(only_stream=False):
    proxy,probability=configured()
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        if not only_stream:
            for group in range(5):
                bind(branches.run,HERE=folder,source=proxy)((7039,group))
            bind(claim.run,HERE=folder,source=proxy)(7039,3,1)
        prior=next(HERE.glob('PROCESS_7039_*.json.gz'))
        with gzip.open(prior) as stream: words=list(map(int,json.load(stream)['streams']['before']))
        shutil.copyfile(HERE/'RelicProcess.java',folder/'RelicProcess.java')
        bind(streams.run,HERE=folder,source=proxy)(7039,9,*words)
        for p in sorted(folder.glob('*.json.gz')):
            d=json.load(gzip.open(p));assert d['status']=='settled'
            for r in d['rows']:
                assert r['physical']['upgrade_chance_before']==0 and r['physical']['upgrade_chance']==float(probability)
            (HERE/('CITY_'+p.name)).write_bytes(p.read_bytes())
        print('Verified original Act 2 measurements',flush=True)

if __name__=='__main__':run('--stream' in sys.argv[1:])
