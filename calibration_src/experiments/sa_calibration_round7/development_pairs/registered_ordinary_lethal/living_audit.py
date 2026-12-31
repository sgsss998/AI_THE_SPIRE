from . import capture
def run():
    h=capture.HERE;db=capture.survey.d;alive=db.read(h/'ORIGINAL_3401_living_skill.json');dead=db.read(h/'ORIGINAL_3401_follow-0.json')
    def strength(row):
        actor=next(m for m in row['actors'] if m['id']=='GremlinNob')
        return actor['current_hp'],next(p['amount'] for p in actor['powers'] if p['id']=='Strength')
    assert alive['rows'][0]['command']==dead['rows'][1]['command']=='play 1'
    assert [strength(r) for r in alive['rows']]==[(5,18),(5,21)]
    assert [strength(r) for r in dead['rows'][1:]]==[(0,18),(0,18)]
    db.write(h/'LIVING_ENRAGE.json',dict(when_living={'from':18,'to':21,'hp':5,'source':db.sha(h/'ORIGINAL_3401_living_skill.json')},when_dead={'from':18,'to':18,'hp':0,'source':db.sha(h/'ORIGINAL_3401_follow-0.json')}))
if __name__=='__main__':run()
