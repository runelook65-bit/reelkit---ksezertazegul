#!/usr/bin/env python3
"""Reel üretim hattı.  python3 reel.py <komut> ...
  init <proje> [--song dosya] [--photos dizin]   boş proje + örnek script.txt
  new  <proje> [script.txt]                      script.txt -> project.json (şablon)
  <proje> <adım...>   adımlar: upscale analyze align plan lyrics mix check render preview export caption cover sheet [[sn,...]] formats
  <proje> all         upscale→analyze→align→plan→mix→check→render→export→caption→cover
  <proje> fast        align→plan→mix→check→preview   (ince ayar döngüsü, ~1 dk; preview.mp4)
  batch <proje1> <proje2> ... -- <adım...>       birden çok projede aynı adımlar
"""
import sys,os,subprocess,json,shutil
KIT=os.path.dirname(os.path.abspath(__file__));T=KIT+'/tools'
def sh(cmd,**k):
    print('$',' '.join(map(str,cmd)),flush=True);subprocess.run(cmd,check=True,**k)
def env():
    e=dict(os.environ)
    try:e['NODE_PATH']=subprocess.check_output(['npm','root','-g'],text=True).strip()
    except Exception:pass
    return e
def mux(src,aud,out):
    sh(['ffmpeg','-y','-loglevel','error','-i',src,'-i',aud,'-map','0:v','-map','1:a','-c','copy','-shortest','-movflags','+faststart',out])
def init(argv):
    P=os.path.abspath(argv[0]);os.makedirs(P+'/assets/photos',exist_ok=True)
    for i,a in enumerate(argv):
        if a=='--song':shutil.copy(argv[i+1],P+'/assets/song.wav') if argv[i+1].endswith('.wav') else sh(['ffmpeg','-y','-loglevel','error','-i',argv[i+1],'-vn','-ar','44100','-ac','2',P+'/assets/song.wav'])
        if a=='--photos':
            for f in os.listdir(argv[i+1]):shutil.copy(os.path.join(argv[i+1],f),P+'/assets/photos/')
    if not os.path.exists(P+'/script.txt'):shutil.copy(KIT+'/templates/script.example.txt',P+'/script.txt')
    print('hazır:',P,'\n  1) script.txt düzenle  2) assets/photos + assets/song.wav  3) vo_a.mp3 …  4) reel.py new',P,' 5) reel.py',P,'all')
def run(P,steps):
    P=os.path.abspath(P);W=P+'/work';py=sys.executable;e=env()
    if steps==['all']:steps='upscale analyze align plan mix check render export caption cover'.split()
    if steps==['fast']:steps='align plan mix check preview'.split()
    i=0
    while i<len(steps):
        s=steps[i];i+=1
        if s in('upscale','analyze','align','plan','mix','check','caption'):sh([py,f'{T}/{s}.py',P])
        elif s=='lyrics':sh([py,f'{T}/lyrics.py',P,'--apply'])
        elif s=='render':sh(['node',KIT+'/engine/render.js',P,'full'],env=e)
        elif s=='preview':
            sh(['node',KIT+'/engine/render.js',P,'full'],env=dict(e,PREVIEW='1'));mux(W+'/preview_silent.mp4',W+'/audio.m4a',P+'/preview.mp4');print('->',P+'/preview.mp4')
        elif s=='cover':sh(['node',KIT+'/engine/render.js',P,'cover'],env=e)
        elif s=='sheet':
            times='[3,8,14,30,40,55,65]'
            if i<len(steps) and steps[i].startswith('['):times=steps[i];i+=1
            sh(['node',KIT+'/engine/render.js',P,'sheet',times],env=e)
        elif s=='export':
            name=json.load(open(P+'/project.json')).get('slug') or os.path.basename(P)
            out=f'{P}/{name}.mp4';mux(W+'/silent.mp4',W+'/audio.m4a',out)
            sh(['ffmpeg','-y','-loglevel','error','-i',out,'-c:v','libx264','-crf','26','-preset','medium','-c:a','copy','-movflags','+faststart',f'{P}/{name}-kucuk.mp4'])
        elif s=='formats':  # 4:5 ve 1:1 (bulanık arka planlı)
            name=json.load(open(P+'/project.json')).get('slug') or os.path.basename(P)
            for tag,w,h in(('4x5',1080,1350),('1x1',1080,1080)):
                sh(['ffmpeg','-y','-loglevel','error','-i',f'{P}/{name}.mp4','-filter_complex',
                    f'[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=30:3[b];[0:v]scale=-2:{h}[f];[b][f]overlay=(W-w)/2:0',
                    '-c:v','libx264','-crf','24','-c:a','copy',f'{P}/{name}-{tag}.mp4'])
        else:sys.exit('bilinmeyen adım: '+s)
def main():
    a=sys.argv[1:]
    if len(a)<2 and not(a and a[0]=='init'):print(__doc__);sys.exit(1)
    if a[0]=='init':init(a[1:])
    elif a[0]=='new':sh([sys.executable,T+'/newproject.py']+a[1:])
    elif a[0]=='batch':
        k=a.index('--');ps,st=a[1:k],a[k+1:]
        for p in ps:
            print('\n=====',p);run(p,list(st))
    else:run(a[0],a[1:])
main()
