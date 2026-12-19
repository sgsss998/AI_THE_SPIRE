from pathlib import Path
from ..registered_ectoplasm_city_loot import source as previous
HERE=Path(__file__).resolve().parent
files=previous.files
def run():
    path=previous.HERE/'FOLLOWING_5965.json'
    src=files.read(path)
    b,a=src['before'],src['after']
    assert b['last']['action']==170 and b['last']['card'] is None and b['last']['hand']
    assert b['actors'][0]['id']=='SNAKE_PLANT' and b['actors'][0]['powers']['POISON']>b['actors'][0]['hp']
    files.write(HERE/'INPUT_5965.json',dict(index=5965,job=src['job'],inputs=src['actions'],pre=b['physics'],post=a['physics'],
                before=b,after=a,physical=src['physical'],post_streams=a['streams'],source=files.sha(path),source_route=src['route']))
if __name__=='__main__':run()
