#!/usr/bin/env python3
"""Reel üretim hattı. Kullanım:  python3 reel.py <projeDizini> <adım...>
Adımlar: upscale analyze align plan mix render export cover sheet [times]  |  all (= upscale..export + cover)
"""
import sys,os,subprocess,json,shutil
KIT=os.path.dirname(os.path.abspath(__file__));T=KIT+'/tools'
def sh(cmd,**k):
    print('$',' '.join(map(str,cmd)),flush=True);subprocess.run(cmd,check=True,**k)
def main():
    if len(sys.argv)<3: print(__doc__);sys.exit(1)
    P=os.path.abspath(sys.argv[1]);steps=sys.argv[2:];W=P+'/work'
    env=dict(os.environ)
    try: env['NODE_PATH']=subprocess.check_output(['npm','root','-g'],text=True).strip()
    except Exception: pass
    py=sys.executable
    if steps==['all']: steps=['upscale','analyze','align','plan','mix','render','export','cover']
    i=0
    while i<len(steps):
        s=steps[i];i+=1
        if s in('upscale','analyze','align','plan','mix'): sh([py,f'{T}/{s}.py',P])
        elif s=='render': sh(['node',KIT+'/engine/render.js',P,'full'],env=env)
        elif s=='cover': sh(['node',KIT+'/engine/render.js',P,'cover'],env=env)
        elif s=='sheet':
            times=steps[i] if i<len(steps) and steps[i].startswith('[') else '[3,8,14,30,40,55,65]';i+=1 if times==(steps[i] if i<len(steps) else None) else 0
            sh(['node',KIT+'/engine/render.js',P,'sheet',times],env=env)
        elif s=='export':
            name=json.load(open(P+'/project.json')).get('slug') or os.path.basename(P)
            out=f'{P}/{name}.mp4';small=f'{P}/{name}-kucuk.mp4'
            sh(['ffmpeg','-y','-loglevel','error','-i',W+'/silent.mp4','-i',W+'/audio.m4a','-map','0:v','-map','1:a','-c','copy','-shortest','-movflags','+faststart',out])
            sh(['ffmpeg','-y','-loglevel','error','-i',out,'-c:v','libx264','-crf','26','-preset','medium','-c:a','copy','-movflags','+faststart',small])
            print('->',out,small)
        else: sys.exit('bilinmeyen adım: '+s)
main()
