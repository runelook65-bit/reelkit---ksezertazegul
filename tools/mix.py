"""Mix: voice + song bed (ducked, stutter, lyric moment) + hit sfx -> work/audio.m4a"""
import sys,os,wave,subprocess,numpy as np
from common import *
SR=44100
def run(pdir):
    p,pdir,work=load_project(pdir);tl=jload(os.path.join(work,'timeline.json'))
    kit=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','engine')
    T=tl['total'];N=int(T*SR);L=tl['L'];D=tl['D'];soff=tl['soff'];song_off=tl['song_off'];ly=tl['lyric']
    w=wave.open(os.path.join(pdir,p['song']['file']))
    assert w.getframerate()==SR,'song must be 44.1 kHz wav (use: ffmpeg -i in -ar 44100 song.wav)'
    x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).reshape(-1,w.getnchannels()).astype(np.float32)/32768
    if x.shape[1]==1:x=np.repeat(x,2,1)
    out=np.zeros((N,2),np.float32)
    def song_at(t0,t1,off):
        s=int((t0+off)*SR);n=int((t1-t0)*SR);seg=x[max(s,0):s+n];pre=max(0,-s);o=int(t0*SR)+pre
        m=min(len(seg),N-o);out[o:o+m]=seg[:m]
    if ly:
        song_at(0,L,soff);song_at(L,T,song_off)
        j=int(L*SR);f=int(0.04*SR);out[j-f//2:j]*=np.linspace(1,0.2,f//2,dtype=np.float32)[:,None];out[j:j+f//2]*=np.linspace(0.2,1,f//2,dtype=np.float32)[:,None]
    else:song_at(0,T,soff)
    real=lambda vt:vt if vt<L else vt+D
    # beat-locked stutter on the glitch window
    if tl['glitch']:
        G0=real(tl['glitch'][0]);G1=real(tl['glitch'][1]);HB=tl['hb'];k=0;ff=int(0.008*SR)
        while True:
            t0=G0+k*HB
            if t0>=G1-1e-6:break
            t1=min(G1,t0+HB);p0=int(t0*SR);p1=int(t1*SR);src=int((t0+song_off)*SR)
            Ln=int([HB,HB/2,HB/4,HB/2][k%4]*SR);seg=x[src:src+Ln].copy()
            seg[:ff]*=np.linspace(0,1,ff,dtype=np.float32)[:,None];seg[-ff:]*=np.linspace(1,0,ff,dtype=np.float32)[:,None]
            pos=p0
            while pos<p1:
                m=min(len(seg),p1-pos);out[pos:pos+m]=seg[:m];pos+=m
            k+=1
    # level envelope (dB) of the music bed, by section
    P=tl['phone_start'] or tl['cue_start'];s0=tl['s0_end'];vo_end=real(tl['hfade'])
    flat=(p.get('mix') or {}).get('style')=='flat'   # referans yapı: müzik baştan duyulur, konuşma altında sidechain ile kısılır
    if flat:kp=[(0,-60),(0.25,-12),(1.6,-16)]
    else:kp=[(0,-70),(s0,-70),(s0+0.6,-16),(P-0.1,-16),(P,-10),(P+1.04,-12),(P+2.4,-20)]
    if ly:kp+=[(L-0.55,-20),(L-0.1,-6),(L,-4),(L+D-0.15,-4),(L+D+0.6,-16 if flat else -19)]
    if tl['glitch']:kp+=[(G0-0.2,-19),(G0,-14),(G1,-14),(G1+0.4,-19)]
    if flat:kp+=[(vo_end-0.3,-16),(vo_end+0.3,-12),(vo_end+1.5,-8),(T-2.0,-7),(T,-60)]
    else:kp+=[(G1+0.9 if tl['glitch'] else vo_end-8,-30),(vo_end+0.2,-30),(vo_end+1.5,-9),(T-2.0,-7),(T,-60)]
    kp=sorted(kp);kk=[kp[0]]
    for a,b in kp[1:]:
        if a>kk[-1][0]+0.01:kk.append((a,b))
    tt=np.arange(N)/SR;db=np.interp(tt,[a for a,b in kk],[b for a,b in kk]);out*=(10**(db/20)).astype(np.float32)[:,None]
    bed=os.path.join(work,'song_bed.wav');o=(np.clip(out,-1,1)*32767).astype(np.int16)
    wv=wave.open(bed,'wb');wv.setnchannels(2);wv.setsampwidth(2);wv.setframerate(SR);wv.writeframes(o.tobytes());wv.close()
    # hit sfx: placed so the hit lands on the phone reveal
    sfx=os.path.abspath(os.path.join(kit,'sfx_hit.wav'));delay=int(max(P-1.0,0)*1000)
    sfx2=os.path.join(work,'sfx_placed.wav');subprocess.run(['ffmpeg','-y','-v','error','-i',sfx,'-af','adelay=%d|%d,atrim=0:%.2f%s'%(delay,delay,T,'' if tl['phone_start'] else ',volume=0'),sfx2],check=True)
    Ld=L+D
    g=("[0]aresample=44100,asplit=2[va][vb];[va]atrim=0:%.3f,asetpts=PTS-STARTPTS,apad=whole_dur=%.2f[v1];"
       "[vb]atrim=%.3f:300,asetpts=PTS-STARTPTS,adelay=%d|%d,apad=whole_dur=%.2f[v2];"
       "[v1][v2]amix=inputs=2:normalize=0:duration=longest,asplit=2[vo][key];[1]atrim=0:%.2f[s0];"
       "[s0][key]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400:makeup=1[s];"
       "[2]apad=whole_dur=%.2f,atrim=0:%.2f[x];[vo][s][x]amix=inputs=3:normalize=0:duration=longest[o];[o]loudnorm=I=-14:TP=-2.0[o2]")%(L,T,L,int(Ld*1000),int(Ld*1000),T,T,T,T)
    if not ly:g=g.replace("atrim=0:%.3f"%L,"atrim=0:300")
    subprocess.run(['ffmpeg','-y','-v','error','-i',os.path.join(work,'vo_vt.wav'),'-i',bed,'-i',sfx2,'-filter_complex',g,'-map','[o2]','-t','%.2f'%T,'-c:a','aac','-b:a','192k',os.path.join(work,'audio.m4a')],check=True)
    print('mix: audio.m4a %.1fs'%T)
if __name__=='__main__':run(sys.argv[1])
