"""Kalite raporu: zamanlama, beat uyumu, ses, fotoğraf kullanımı, altyazı okunurluğu. Çıktı: work/report.json, sonuna kadar yazdırır."""
import sys,os,re,json,subprocess,numpy as np,librosa
from common import *
def ff(args):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats']+args,capture_output=True,text=True);return r.stderr
def run(pdir):
    p,pdir,work=load_project(pdir);tl=jload(work+'/timeline.json');al=jload(work+'/align.json')
    W=[];I=[];beats=np.array(tl['beats']);L,D=tl['L'],tl['D']
    # 1) cue-beat uyumu (şarkı zamanında)
    off=[]
    for c in tl['cues']:
        vt=c[0]                                  # plan.py: cue zamanı vt cinsinden
        st=vt+tl['soff'] if vt<L else vt+D+tl['song_off']
        off.append(abs(beats-st).min())
    off=np.array(off);I.append('cue-beat: ort %.0f ms, max %.0f ms'%(off.mean()*1000,off.max()*1000))
    bad=int((off>0.12).sum())
    if bad:W.append('%d cue beat\'e 120 ms\'den uzak (snap toleransı dışında kaldı)'%bad)
    # 2) fotoğraf kullanımı
    used=set()
    def walk(x):
        if isinstance(x,(list,tuple)):
            if x and isinstance(x[0],int) and len(x)>=4:used.add(x[0])
            for y in x:walk(y)
        elif isinstance(x,dict):
            for y in x.values():walk(y)
    walk([c[3] for c in tl['cues']]);walk(tl['glitch_seq']);walk(tl.get('hook_underlay'));walk(tl['lyric'] and [tl['lyric']['crops'],[l.get('crop') for l in tl['lyric']['lines']]]);used.add(tl['phone_art'])
    walk(p.get('cover',{}).get('crop') and tl['project']['cover']['crop'])
    unused=[x['name'] for i,x in enumerate(tl['photos']) if i not in used]
    I.append('fotoğraf: %d/%d kullanıldı'%(len(tl['photos'])-len(unused),len(tl['photos'])))
    if unused:W.append('kullanılmayan fotoğraf: '+', '.join(unused))
    # 3) altyazı okunurluğu (cümle başına hız + kelime süresi)
    for s in al['sentences']:
        d=max(s['t1']-s['t0'],0.1);cps=len(s['text'].replace(' ',''))/d
        if cps>22:W.append('%s çok hızlı (%.0f harf/sn): %s'%(s['id'],cps,s['text'][:30]))
        if len(s['text'])>58:W.append('%s uzun (%d karakter, 2 satıra sığmayabilir)'%(s['id'],len(s['text'])))
    # 4) ses
    a=work+'/audio.m4a'
    if os.path.exists(a):
        o=ff(['-i',a,'-af','ebur128=peak=true','-f','null','-'])
        m=re.search(r'I:\s+(-?[\d.]+) LUFS',o[o.rfind('Summary'):]);lu=float(m.group(1)) if m else None
        pk=re.search(r'Peak:\s+(-?[\d.]+) dBFS',o[o.rfind('Summary'):]);pk=float(pk.group(1)) if pk else None
        I.append('ses: %s LUFS, true peak %s dBFS'%(lu,pk))
        if lu is not None and abs(lu+14)>1.5:W.append('LUFS hedeften (-14) uzak: %s'%lu)
        if pk is not None and pk>-1.0:W.append('true peak yüksek: %s dBFS'%pk)
        tmp=work+'/_audio_check.wav';subprocess.run(['ffmpeg','-y','-loglevel','error','-i',a,'-ac','1','-ar','22050',tmp],check=True)
        y,sr=librosa.load(tmp,sr=22050,mono=True);dur=len(y)/sr;os.remove(tmp)
        if abs(dur-tl['total'])>0.2:W.append('ses süresi %.2f ≠ video %.2f'%(dur,tl['total']))
        clip=int((np.abs(y)>0.999).sum())
        if clip:W.append('kırpılma: %d örnek'%clip)
        # ses sessizlik boşlukları (konuşma sırasında müzik/ses yok mu)
        sil=[x for x in re.findall(r'silence_start: ([\d.]+)',ff(['-i',a,'-af','silencedetect=n=-45dB:d=0.4','-f','null','-']))]
        if sil:W.append('%d yerde ses -45 dB altına düşüyor (ilk: %ss)'%(len(sil),sil[0]))
    # 5) konuşma
    vo=work+'/vo_vt.wav'
    if os.path.exists(vo):
        y,sr=librosa.load(vo,sr=22050,mono=True)
        rms=lambda a:20*np.log10(np.sqrt((a**2).mean())+1e-9)
        sp=np.concatenate([y[int(s['t0']*sr):int(s['t1']*sr)] for s in al['sentences']])
        I.append('konuşma RMS: %.1f dB'%rms(sp))
        d=np.abs(np.diff(y));cl=int((d>max(0.35,12*np.sqrt((y**2).mean()))).sum())
        if cl:W.append('olası klik/süreksizlik: %d nokta (konuşma kaydında)'%cl)
        gaps=[b['t0']-a['t1'] for a,b in zip(al['sentences'],al['sentences'][1:])]
        lg=[round(g,2) for g in gaps if g>1.2]
        if lg:I.append('uzun boşluklar (lirik anı olabilir): %s'%lg)
    # 5b) güvenli alan (1080x1920). Meta reklam: üst 269, alt 672(→y 1248), yan 65; gevşek organik: üst 220, alt 420(→y 1500)
    cy=p.get('caption_y',1200);cyp=p.get('caption_y_phone',1440);by=p.get('brand_y',250)
    for name,y in(('altyazı',cy),('altyazı (telefon sahnesi)',cyp)):
        bot=y+46  # son satırın tabanı ≈ baseline+46 (66 px yazı)
        if bot>1500:W.append('%s alt kenarı y=%d: Instagram alt arayüzüne (y>1500) giriyor'%(name,bot))
        elif bot>1248:I.append('%s alt kenarı y=%d: reklam güvenli alanının (1248) altında, organik şablon (1500) içinde'%(name,bot))
        else:I.append('%s alt kenarı y=%d: güvenli'%(name,bot))
    if by-30<220:W.append('logo üst kenarı y=%d: üst güvenli alana (220) giriyor'%(by-30))
    # 6) süre
    if not (20<=tl['total']<=90):W.append('toplam süre %.1f sn (Reels için 20–90 sn önerilir)'%tl['total'])
    I.append('toplam: %.2f sn, %d cue'%(tl['total'],len(tl['cues'])))
    jdump({'info':I,'warnings':W},work+'/report.json')
    print('\n'.join('  ✓ '+x for x in I))
    print('\n'.join('  ! '+x for x in W) if W else '  hiç uyarı yok')
if __name__=='__main__':run(sys.argv[1])
