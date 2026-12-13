"""Şarkı sözü zamanı: project.json -> lyric_source {lines:[{en,tr,big?}], lang, search:[a,b]} verilir;
vokal öne çıkarılır (Demucs varsa o, yoksa orta kanal + bant geçiren + harmonik), Whisper kelime zamanı verir,
söz metni DP ile hizalanır. Çıktı: work/lyric_suggest.json ve (--apply) project.json içindeki lyric.song_start/dur/lines.
Not: otomatik sonuç ÖNERİdir; 'sheet' + dinleme ile doğrulayın."""
import sys,os,re,subprocess,numpy as np,librosa,soundfile as sf
from common import *
from align import dp_align,tokens,norm
def vocal_track(song,a,b,work):
    y,sr=sf.read(song,always_2d=True);y=y.astype(np.float32);a_i,b_i=int(a*sr),int(b*sr);y=y[a_i:b_i]
    out=work+'/_vocal.wav'
    try:
        import demucs.separate  # noqa  (ağırlıklar indirilebiliyorsa)
        tmp=work+'/_seg.wav';sf.write(tmp,y,sr)
        subprocess.run([sys.executable,'-m','demucs.separate','--two-stems','vocals','-o',work+'/_dm',tmp],check=True,capture_output=True)
        v=work+'/_dm/htdemucs/_seg/vocals.wav';m,_=librosa.load(v,sr=16000,mono=True);method='demucs'
    except Exception:
        # Demucs yoksa ham miks: denemede kenar-süzgeç/HPSS vokali bozdu, ham miks + söz metni ipucu daha iyi çıktı
        m=librosa.resample(y.mean(1),orig_sr=sr,target_sr=16000);method='raw-mix(fallback)'
    sf.write(out,m,16000);return out,method
def run(pdir,apply=False):
    p,pdir,work=load_project(pdir);src=p.get('lyric_source');assert src,'project.json içinde lyric_source yok'
    a,b=src.get('search',[0,60]);lang=src.get('lang','en')
    wav,method=vocal_track(os.path.join(pdir,p['song']['file']),a,b,work)
    cache=work+'/lyric_asr.json'
    key='%s_%s_%s'%(a,b,method)
    c=jload(cache) if os.path.exists(cache) else {}
    if key not in c:
        from faster_whisper import WhisperModel
        os.environ.setdefault('HF_HUB_DISABLE_XET','1')
        m=WhisperModel('small',device='cpu',compute_type='int8')
        y,_=librosa.load(wav,sr=16000,mono=True)
        prompt=' '.join(l['en'] for l in src['lines'])
        seg,_=m.transcribe(y,language=lang,word_timestamps=True,vad_filter=False,condition_on_previous_text=False,beam_size=5,initial_prompt=prompt)
        c[key]=[(w.word.strip(),round(float(w.start)+a,2),round(float(w.end)+a,2)) for s in seg for w in s.words];jdump(c,cache)
    tok=tokens(c[key]);words=[w for l in src['lines'] for w in l['en'].split()]
    t=dp_align(words,tok,free_ends=True);k=0;lines=[]
    for l in src['lines']:
        n=len(l['en'].split());seg=t[k:k+n];k+=n;lines.append((min(x[0] for x in seg),max(x[1] for x in seg)))
    s0=max(lines[0][0]-0.15,0);dur=lines[-1][1]+0.3-s0
    res={'method':method,'song_start':round(s0,2),'dur':round(dur,2),'lines':[dict(d0=round(x-s0,2),d1=round(y_-s0,2),**{k2:v for k2,v in l.items() if k2 in('en','tr','big','crop')}) for (x,y_),l in zip(lines,src['lines'])]}
    for i in range(len(res['lines'])-1):res['lines'][i]['d1']=res['lines'][i+1]['d0']  # çizgiler kesintisiz
    res['lines'][-1]['d1']=round(dur,2)
    jdump(res,work+'/lyric_suggest.json')
    print('lyrics: %s, başlangıç %.2fs, süre %.2fs'%(method,res['song_start'],res['dur']))
    for l in res['lines']:print('  %.2f-%.2f  %s'%(l['d0'],l['d1'],l['en']))
    if apply:
        P=jload(pdir+'/project.json');ly=P.setdefault('lyric',{'after':src.get('after'),'pad':0.3,'crops':[]})
        ly.update(song_start=res['song_start'],dur=res['dur'],lines=res['lines']);jdump(P,pdir+'/project.json');print('project.json güncellendi')
if __name__=='__main__':run(sys.argv[1],'--apply' in sys.argv)
