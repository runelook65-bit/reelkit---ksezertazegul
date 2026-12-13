"""Voice alignment: recorded parts + script -> work/align.json + work/vo_vt.wav
Whisper gives rough word times; script text is the truth; sentence edges come from silence (VAD)."""
import sys,os,re,difflib,numpy as np,librosa,soundfile as sf
from common import *
SR=44100
norm=lambda s:re.sub(r'[^\wçğıöşü]','',s.lower().replace('İ','i').replace('I','ı'))
NUM={'7':['yedi'],'47':['kırk','yedi'],'4':['dört'],'16':['on','altı']}
def asr(path,lang,cache):
    c=jload(cache) if os.path.exists(cache) else {}
    key=os.path.splitext(os.path.basename(path))[0]
    if key in c:return c[key]
    from faster_whisper import WhisperModel
    os.environ.setdefault('HF_HUB_DISABLE_XET','1')
    m=WhisperModel('small',device='cpu',compute_type='int8')
    y,_=librosa.load(path,sr=16000,mono=True)
    seg,_=m.transcribe(y,language=lang,word_timestamps=True,vad_filter=False,condition_on_previous_text=False,beam_size=5)
    c[key]=[(w.word.strip(),round(float(w.start),2),round(float(w.end),2)) for s in seg for w in s.words];jdump(c,cache);return c[key]
def tokens(lst):
    out=[]
    for w,a,b in lst:
        n=norm(w)
        if n in NUM:
            k=NUM[n];d=(b-a)/len(k)
            for i,x in enumerate(k):out.append((x,a+i*d,a+(i+1)*d))
        else:out.append((n,a,b))
    return out
def dp_align(script,tok,free_ends=False):
    S=[norm(w) for w in script];n,m=len(S),len(tok)
    sim=lambda i,j:difflib.SequenceMatcher(None,S[i],tok[j][0]).ratio()
    D=np.zeros((n+1,m+1));T=np.zeros((n+1,m+1),int);D[:,0]=-np.arange(n+1)*0.6;D[0,:]=0 if free_ends else -np.arange(m+1)*0.6
    for i in range(1,n+1):
        for j in range(1,m+1):
            c=[D[i-1,j-1]+(sim(i-1,j-1)*2-1),D[i-1,j]-0.6,D[i,j-1]-0.6];k=int(np.argmax(c));D[i,j]=c[k];T[i,j]=k
    i,j=n,(int(np.argmax(D[n,:])) if free_ends else m);res=[None]*n
    while i>0 and j>0:
        k=T[i,j]
        if k==0:res[i-1]=tok[j-1];i-=1;j-=1
        elif k==1:i-=1
        else:j-=1
    t=[(r[1],r[2]) if r else None for r in res]
    for i,x in enumerate(t):
        if x is None:
            l=next((t[k] for k in range(i-1,-1,-1) if t[k]),(0,0));r=next((t[k] for k in range(i+1,len(t)) if t[k]),l);t[i]=(l[1],max(l[1],r[0]))
    return t
def run(pdir):
    p,pdir,work=load_project(pdir)
    sents={s['id']:s['text'] for s in p['script']};order=[s['id'] for s in p['script']]
    lang=p.get('language','tr');cache=os.path.join(work,'asr_cache.json')
    buf=np.zeros(int(300*SR),np.float32);at=0.0;prev_end=None;words_all={};bounds_all={}
    for part in p['voice']['parts']:
        path=os.path.join(pdir,part['file']);y,_=librosa.load(path,sr=SR,mono=True)
        if 'at' in part:at=part['at']
        elif prev_end is not None:at=prev_end+part.get('gap',0.35)
        else:at=0.0
        ids=part['sentences'];sw=[w for i in ids for w in sents[i].split()]
        tok=tokens(asr(path,lang,cache));t=dp_align(sw,tok)
        yy,_=librosa.load(path,sr=22050,mono=True)
        regs=[(a/22050,b/22050) for a,b in librosa.effects.split(yy,top_db=32,frame_length=1024,hop_length=256)]
        k=0;prev_sb=-9
        for sid in ids:
            n=len(sents[sid].split());a=t[k][0];b=t[k+n-1][1]
            rs=[ra for ra,rb in regs if abs(ra-a)<0.7 and ra<=a+0.45];re_=[rb for ra,rb in regs if abs(rb-b)<0.6]
            sa=min(rs,key=lambda x:abs(x-a)) if rs else a;sb=min(re_,key=lambda x:abs(x-b)) if re_ else b
            if sa<prev_sb+0.03:sa=prev_sb+0.03
            ws=[[x+at,z+at] for x,z in t[k:k+n]];ws[0][0]=sa+at;ws[-1][1]=sb+at
            for q in range(1,n):
                if ws[q][0]<ws[q-1][0]:ws[q][0]=ws[q-1][0]
            words_all[sid]=[[w,round(a_,3),round(b_,3)] for w,(a_,b_) in zip(sents[sid].split(),ws)]
            bounds_all[sid]=(round(sa+at,3),round(sb+at,3));prev_sb=sb;k+=n
        p0=int(at*SR);buf[p0:p0+len(y)]+=y;prev_end=at+len(y)/SR
    end=prev_end;buf=buf[:int((end+1)*SR)]
    r=librosa.feature.rms(y=buf)[0];m=r>0.2*r.max();cur=20*np.log10(np.sqrt((r[m]**2).mean()));g=10**((-17.8-cur)/20);buf*=g
    sf.write(os.path.join(work,'vo_vt.wav'),buf,SR)
    sentences=[{'id':i,'text':sents[i],'t0':bounds_all[i][0],'t1':bounds_all[i][1],'words':words_all[i]} for i in order]
    words=[w for i in order for w in words_all[i]]
    jdump({'sentences':sentences,'words':words,'vo_end':round(end,3)},os.path.join(work,'align.json'))
    print('align: %d sentences, %d words, vo ends %.2fs (gain %.1f dB)'%(len(sentences),len(words),end,20*np.log10(g)))
if __name__=='__main__':run(sys.argv[1])
