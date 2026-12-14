"""script.txt -> project.json (şablon tabanlı). Kullanım: reel.py new <proje> [script.txt]
Biçim:
  # title: Sanatçı – Şarkı        # brand: cicero      # cta: ...      # lang: tr
  # hashtags: #a #b               # song: assets/song.wav   # intro_offset: 1.3
  # phone_title: Şarkı            # phone_sub: Sanatçı — Albüm   # phone_date: Cumartesi, 27 Mayıs   # phone_time: 1:21
  # highlight: Kelime1 Kelime2    (sarı vurgulanan kelimeler)   # cover_kicker: SANATÇI · ŞARKI
  Her satır bir cümle (s0,s1,…). '---' yeni ses kaydı (vo_b…). Cümle sonuna etiket: {phone} {num=7:47|ETİKET} {wave} {glitch=start} {glitch=end}
  [lyric search=28-48 lang=en] … 'İngilizce = Türkçe' (sonuna ' !' büyük) … [/lyric]  → o cümleden sonra şarkıdan an eklenir
Fotoğraflar assets/photos/ içinden otomatik (s/b olanlar bw işaretlenir)."""
import sys,os,re,glob,json,colorsys
import numpy as np
from PIL import Image
from common import *
CROPS=[(0.5,0.35,1.8,2.1),(0.42,0.74,1.6,1.8),(0.5,0.4,1.5,1.8),(0.66,0.38,1.5,1.8),(0.55,0.5,1.5,1.8),(0.5,0.3,1.2,1.5),(0.5,0.35,1.6,1.8),(0.5,0.5,1.05,1.3)]
def is_bw(f):
    try:
        im=Image.open(f).convert('HSV').resize((64,64));return float(np.asarray(im)[...,1].mean())<25
    except Exception:return False
def run(pdir,script=None):
    pdir=os.path.abspath(pdir);os.makedirs(pdir+'/assets/photos',exist_ok=True);script=script or pdir+'/script.txt'
    H={};parts=[[]];sc=[];ly=None;lyl=[];tags={}
    for raw in open(script,encoding='utf-8'):
        line=raw.strip()
        if not line:continue
        m=re.match(r'#\s*(\w+):\s*(.*)',line)
        if m:H[m.group(1)]=m.group(2);continue
        if line=='---':parts.append([]);continue
        m=re.match(r'\[lyric(.*)\]',line)
        if m:
            ly={k:v for k,v in re.findall(r'(\w+)=(\S+)',m.group(1))};ly['after']='s%d'%(len(sc)-1);continue
        if line=='[/lyric]':ly['lines']=lyl;lyl=[];tags['_lyric']=ly;ly=None;continue
        if ly is not None:
            big=line.endswith('!');line=line.rstrip('! ').strip();en,tr=[x.strip() for x in line.split('=',1)]
            lyl.append(dict(en=en,tr=tr,**({'big':1} if big else {})));continue
        marks=re.findall(r'\{([^}]*)\}',line);text=re.sub(r'\s*\{[^}]*\}','',line).strip()
        sid='s%d'%len(sc);sc.append({'id':sid,'text':text});parts[-1].append(sid);tags[sid]=marks
    photos=[];files=sorted(glob.glob(pdir+'/assets/photos/*'))
    for i,f in enumerate(files):photos.append({'name':'p%02d'%(i+1),'file':'photos/'+os.path.basename(f),'bw':is_bw(f)})
    assert photos,'assets/photos/ boş: fotoğrafları ekleyin'
    N=[x['name'] for x in photos];ci=0
    def nxt():
        nonlocal ci;n=N[ci%len(N)];c=CROPS[ci%len(CROPS)];ci+=1;return [n]+list(c)
    cues=[];glitch={};seq=[nxt() for _ in range(min(8,len(N)))]
    for s in sc[1:]:
        sid=s['id'];m=tags[sid];done=False
        for t in m:
            if t=='phone':cues.append({'at':sid,'type':'phone','params':{'k':sum(1 for c in cues if c['type']=='phone')}});done=True
            elif t.startswith('num='):
                n,lab=t[4:].split('|');cues.append({'at':sid+'.w0','type':'num','params':{'n':n,'label':lab,'crop':nxt()}});done=True
            elif t=='wave':cues.append({'at':sid,'type':'wave','params':{'cols':['#220a24','#ffb3a8'],'sphere':0}});done=True
            elif t=='glitch=start':glitch['from']=sid+'.w0'
            elif t=='glitch=end':glitch['to']=sid+'.w0'
        if not done:cues.append({'at':sid,'type':'photo','params':nxt()})
    if glitch.get('from') and glitch.get('to'):glitch['seq']=seq
    else:glitch=None
    phone_art=N[0]
    SER={}
    if H.get('series'):   # seri ön ayarı: series/<ad>/series.json (tema, ortak CTA, etiket, hashtag)
        sp=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'series',H['series'],'series.json')
        if os.path.exists(sp):SER=json.load(open(sp,encoding='utf-8'))
    P={'slug':os.path.basename(pdir),'title':H.get('title',os.path.basename(pdir)),'brand':H.get('brand','cicero'),'cta':H.get('cta','Kaydet.'),
       'hl_words':H.get('highlight','').split(),'hashtags':H.get('hashtags','').split(),'language':H.get('lang','tr'),
       'song':{'file':H.get('song','assets/song.wav'),'intro_offset':float(H.get('intro_offset',1.3))},'photos':photos,
       'voice':{'parts':[dict({'file':'assets/vo_%s.mp3'%'abcdefgh'[i],'sentences':ids},**({'gap':0.33} if i else {})) for i,ids in enumerate(parts) if ids]},
       'script':sc,'cues':cues,'hook_underlay':nxt(),
       'phone':{'art':phone_art,'date':H.get('phone_date','Cumartesi, 27 Mayıs'),'time':H.get('phone_time','1:21'),'title':H.get('phone_title',H.get('title','')),'sub':H.get('phone_sub','')},
       'cover':{'crop':nxt(),'kicker':H.get('cover_kicker',H.get('title','').upper()),'lines':[{'text':w} for w in sc[0]['text'].rstrip('.').split()[:-1] and [' '.join(sc[0]['text'].rstrip('.').split()[:-1]),sc[0]['text'].rstrip('.').split()[-1]+('' if sc[0]['text'].rstrip('.')[-1] in '?!' else '.')]]},
       'hero':{'first':9,'last':9}}
    if len(P['cover']['lines'])>1:P['cover']['lines'][-1]['color']='#ffeb3b'
    if glitch:P['glitch']=glitch
    L=tags.get('_lyric')
    if L:
        a,b=[float(x) for x in L.get('search','0-60').split('-')]
        P['lyric_source']={'lang':L.get('lang','en'),'search':[a,b],'lines':L['lines']}
        P['lyric']={'after':L['after'],'pad':0.3,'song_start':a,'dur':10.0,'lines':[dict(d0=2.5*i,d1=2.5*(i+1),**l) for i,l in enumerate(L['lines'])],'crops':[nxt() for _ in range(6)]}
    if SER:
        P['theme']=SER.get('theme');P['cta']=H.get('cta') or SER.get('cta',P['cta'])
        P['hashtags']=list(dict.fromkeys(P['hashtags']+SER.get('hashtags',[])))
        if H.get('episode'):P['episode_label']='%s · %02d'%(SER.get('label',H['series'].upper()),int(H['episode']))
        for k in ('caption_size','brand_logo_w'):
            if k in SER:P[k]=SER[k]
    if H.get('style')=='long-hold':   # referans yapı: siyah açılış, 20 vuruşluk (~7 sn) uzun kareler, lirik çubukları, baştan müzik
        P['cues']=[];P['auto_cues']={'start':'s1','hold_sec':float(H.get('hold_sec',0)) or None}
        P['hero']={'first':0,'last':0};P['lyric_style']='bars';P['mix']={'style':'flat'};P['caption_size']=44
        P.pop('hook_underlay',None);P.pop('glitch',None);P.pop('phone',None)
    jdump(P,pdir+'/project.json');print('project.json yazıldı: %d cümle, %d cue, %d fotoğraf, %d ses bölümü'%(len(sc),len(cues),len(photos),len(P['voice']['parts'])))
if __name__=='__main__':run(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
