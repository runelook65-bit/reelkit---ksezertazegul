"""Çıktılar: caption.txt (Instagram metni), subs.srt (altyazı). Gerçek (video) zamanında."""
import sys,os
from common import *
def fmt(t):
    ms=int(round(t*1000));h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return '%02d:%02d:%02d,%03d'%(h,m,s,ms)
def run(pdir):
    p,pdir,work=load_project(pdir);al=jload(work+'/align.json');tl=jload(work+'/timeline.json')
    L,D=tl['L'],tl['D'];real=lambda t:t if t<L else t+D
    out=[];n=0
    for s in al['sentences']:
        n+=1;out.append('%d\n%s --> %s\n%s\n'%(n,fmt(real(s['t0'])),fmt(real(s['t1'])),s['text']))
    open(pdir+'/subs.srt','w').write('\n'.join(out))
    sc=p['script'];hook=sc[0]['text']
    body=[x['text'] for x in sc[1:4]]
    tags=p.get('hashtags') or ['#reels','#müzik','#şarkı','#keşfet']
    cap=p.get('caption') or '%s\n\n%s\n\n%s\n\n%s'%(hook,' '.join(body),p.get('cta',''),' '.join(tags))
    open(pdir+'/caption.txt','w').write(cap.strip()+'\n')
    print('caption: caption.txt, subs.srt (%d satır)'%n)
if __name__=='__main__':run(sys.argv[1])
