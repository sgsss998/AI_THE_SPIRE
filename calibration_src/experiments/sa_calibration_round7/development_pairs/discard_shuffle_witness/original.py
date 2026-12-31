"""Run the installed game's CardGroup.shuffle with the recorded pre-command stream words."""
import json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.common_relic193.pools import ROOT
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR
from ... import campaign
from .trigger import HERE

def run(labels):
    assert campaign.sha(JAR)==RETAIL
    ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    result=[]
    with TemporaryDirectory() as temp:
        d=Path(temp);boot=d/'boot';src=d/'HeadlessBoot.java'
        template=(ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text()
        marker='"characters.AbstractPlayer"'
        src.write_text(template.replace(marker,'"cards.AbstractCard","cards.CardGroup","cards.green.Strike_Green",'+marker))
        def do(*args):
            proc=subprocess.run([java,*args],cwd=d,capture_output=True,text=True)
            if proc.returncode:raise RuntimeError(proc.stdout[-300:]+proc.stderr[-1000:])
            return proc.stdout
        do('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,campaign.HERE/'neow/RetailBox.java',HERE/'RetailShuffle.java')
        do('-cp',f'{d}:{cp}','HeadlessBoot',JAR,boot)
        for label in labels:
            case=campaign.read(HERE/f'RNG-{label}.json')
            for z in case['observations']:
                words=z['before_words']; n=z['discard_before']
                text=do('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailShuffle',*map(str,words),str(n))
                _,slots,*ending=next(line for line in text.splitlines() if line.startswith('PERM\t')).split('\t')
                permutation=json.loads(slots);post=list(map(int,ending))
                assert sorted(permutation)==list(range(n)) and post==z['after_words']
                hand,discard,draw,*_=z['prior_cards'];post_hand,post_discard,post_draw,*_=z['resulting_cards']
                permuted=[discard[k] for k in permutation]
                original_source=z['action']%10
                retained=hand[:original_source]+hand[original_source+1:]
                picked=len(post_hand)-len(retained)-len(draw)
                assert picked>0 and post_hand==retained+list(reversed(draw))+list(reversed(permuted[-picked:]))
                assert post_draw==permuted[:-picked] and post_discard==[]
                result.append(dict(seed=case['seed'],input_number=z['input_number'],before_words=words,after_words=post,discard_size=n,
                                   retail_permutation=permutation,drawn_old_pile=len(draw),drawn_shuffled=picked,
                                   physical_ids_drawn=[c[1] for c in post_hand[len(retained):]]))
    assert result
    campaign.write(HERE/'ORIGINAL.json',dict(retail_sha256=RETAIL,cases=result))
    print(result)
if __name__=='__main__':run(sys.argv[1:])
