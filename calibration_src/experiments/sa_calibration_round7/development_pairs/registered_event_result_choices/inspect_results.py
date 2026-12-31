from . import source,edition
if __name__=='__main__':
    for item in source.cases():
        e,s,f=source.c.replay(edition,item['job'],item['prefix']);print(item['index'],f.page,f.action_gaps,source.c.legal(f),flush=True)
