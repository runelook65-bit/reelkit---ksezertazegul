import json,os,sys
def load_project(pdir):
    pdir=os.path.abspath(pdir)
    p=json.load(open(os.path.join(pdir,'project.json')))
    work=os.path.join(pdir,'work');os.makedirs(work,exist_ok=True)
    return p,pdir,work
def jload(path):return json.load(open(path))
def jdump(o,path):json.dump(o,open(path,'w'),ensure_ascii=False,indent=1)
