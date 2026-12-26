"""Choose a new physical card in Match and Keep when the same pair was tried twice."""
def choose(raw,legal):
    game=raw['game_state'];view=game['screen_state']
    if game['screen_type']!='EVENT' or view.get('event_id')!='Match and Keep!' or 'choose' not in raw['available_commands']:
        return None
    choices=game['choice_list'];rows=view['options']
    if not 2<=len(rows)<=12 or len(choices)!=len(rows):return None
    for j,(name,physical) in enumerate(zip(choices,rows)):
        if (name.startswith('card') and name[4:].isdigit() and int(name[4:])<12 and physical['choice_index']==j
                and physical['label'].lower()==name and not physical['disabled'] and 110+j in legal):
            return 110+j
    return None
