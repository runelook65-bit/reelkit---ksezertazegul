"""Plan: project.json + align.json + analysis.json -> work/timeline.json (everything the renderer and mixer need)."""
import sys,os,re
import numpy as np
from common import *
def run(pdir):
    p,pdir,work=load_project(pdir)
    al=jload(os.path.join(work,'align.json'));an=jload(os.path.join(work,'analysis.json'))
    S={s['id']:s for s in al['sentences']};words=al['words']
    names=[ph['name'] for ph in p['photos']];idx=lambda n:names.index(n)
    def A(spec,dt=0.0):
        mt=re.fullmatch(r't(\d+(?:\.\d+)?)',spec)
        if mt:return float(mt.group(1))+dt   # mutlak vt saniyesi
        m=re.fullmatch(r's(\d+)(?:\.(end|w(\d+)))?',spec)
        assert m,'bad anchor '+spec
        s=S['s'+m.group(1)]
        if m.group(2) is None:t=s['t0']
        elif m.group(2)=='end':t=s['t1']
        else:t=s['words'][int(m.group(3))][1]
        return t+dt
    def crop(c):return [idx(c[0])]+list(c[1:])
    # --- time mapping (vt = voice timeline; real = video timeline incl. lyric insert)
    ly=p.get('lyric');soff=p['song']['intro_offset']
    if ly:
        L=A(ly['after']+'.end')+ly.get('pad',0.3);D=ly['dur'];song_off=ly['song_start']-L
    else:L=1e9;D=0;song_off=0
    real=lambda vt:vt if vt<L else vt+D
    songOf=lambda vt:vt+soff if vt<L else vt+D+song_off
    vtOf=lambda st,ref:st-soff if ref<L else st-D-song_off
    beats=an['beats']
    def snap(vt,tol=0.22):
        st=songOf(vt);b=min(beats,key=lambda x:abs(x-st));w=vtOf(b,vt)
        return w if abs(w-vt)<tol else vt
    # --- cues
    cue_list=list(p['cues'])
    ac=p.get('auto_cues')
    if ac:   # referans yapı: uzun kareler, beat ızgarasında (hold_beats vuruşta bir kesim)
        iv=float(np.median(np.diff(beats)));t0a=A(ac.get('start','s1'))
        end_t=words[-1][2]+0.2;k=0;pool=[ph['name'] for ph in p['photos'] if ph['name'] not in ac.get('skip',[])]
        hs=ac.get('hold_sec') or min(7.2,max(4.5,(end_t-t0a)/len(pool)));hold=max(1,round(hs/iv))   # referans: ~7 sn; tüm fotoğraflar sığsın diye en az 4,5 sn
        crops=ac.get('crops',{})
        while t0a+k*hold*iv<end_t-1.5:
            nm=pool[k%len(pool)];cr=crops.get(nm,[0.5,0.4,1.0,1.05])
            cue_list.append({'at':'t%.3f'%(t0a+k*hold*iv),'type':'photo','params':[nm]+list(cr)});k+=1
        cue_list.sort(key=lambda c:A(c['at'],c.get('dt',0.0)))
    starts=[snap(A(c['at'],c.get('dt',0.0))) for c in cue_list]
    hero=p.get('hero',{'first':9,'last':9})
    hero0=words[hero['first']][1]-0.05;hero1=(words[len(words)-hero['last']][1]-0.1) if hero['last'] else 1e9
    hfade=words[-1][2];ec=hfade+0.24;eoc=ec+0.4
    cues=[]
    for i,c in enumerate(cue_list):
        t0=starts[i];t1=starts[i+1] if i+1<len(starts) else eoc
        par=c['params']
        if c['type']=='photo':par=crop(par)
        elif c['type']=='num':par=dict(par,crop=crop(par['crop']))
        cues.append([round(t0,3),round(t1,3),c['type'],par,c.get('overlay'),round(t0,3)])
    # --- glitch / dissolves
    gl=p.get('glitch');glitch=None;gseq=[]
    if gl:glitch=[round(snap(A(gl['from'])),3),round(snap(A(gl['to'])),3)];gseq=[crop(c) for c in gl['seq']]
    diss=[{'t0':round(A(d['from']),3),'t1':round(A(d['to']),3),'lines':d['lines']} for d in p.get('dissolves',[])]
    lyric=None
    if ly:
        lines=[]
        for l in ly['lines']:
            e={'t0':round(L+l['d0'],3),'t1':round(L+l['d1'],3),'en':l['en'],'tr':l['tr'],'big':l.get('big',0)}
            if l.get('crop'):e['crop']=crop(l['crop'])
            lines.append(e)
        lyric={'start':round(L,3),'dur':D,'song_start':ly['song_start'],'lines':lines,'crops':[crop(c) for c in ly['crops']]}
    proj=dict(p);proj['cover']=dict(p['cover'],crop=crop(p['cover']['crop'])) if p.get('cover') else {}
    phone_cue=next((c for c in cues if c[2]=='phone'),None)
    tl={'project':{k:proj.get(k) for k in ['brand','cta','hl_words','phone','cover','lyric_style','transition_dur','theme','episode_label','episode_y','beat_pulse','cut_glitch','brand_logo','brand_logo_w','caption_y','caption_y_phone','brand_y','caption_size','caption_upper','brand_gap']},
        'photos':[{'name':x['name'],'file':x['file'],'bw':x.get('bw',False)} for x in p['photos']],
        'beats':beats,'hb':an.get('hb') or (sorted([b-a for a,b in zip(beats,beats[1:])])[len(beats)//2]/2),'soff':soff,'cues':cues,'glitch':glitch,'glitch_seq':gseq,'dissolves':diss,'lyric':lyric,
        'hero0':hero0,'hero1':hero1,'hfade':hfade,'ec':ec,'eoc':eoc,'hero_n':[hero['first'],hero['last']],
        'cue_start':cues[0][0],'hook_underlay':crop(p['hook_underlay']) if p.get('hook_underlay') else None,
        'imsg':(dict(p['imsg'],art=idx(p['imsg']['art'])) if p.get('imsg') else None),
        'phone_art':idx(p['phone']['art']) if p.get('phone') else 0,
        'phone_start':phone_cue[0] if phone_cue else None,'vo_end_vt':al['vo_end'],
        'total':round(real(ec)+p.get('end_hold',(p['imsg']['dur']+3.0) if p.get('imsg') else 3.0),2),'L':L,'D':D,'song_off':song_off,'s0_end':S['s0']['t1']}
    jdump(tl,os.path.join(work,'timeline.json'));jdump(al['words'],os.path.join(work,'words.json'))
    print('plan: %d cues, glitch %s, total %.2fs, phone at %.2fs'%(len(cues),glitch,tl['total'],tl['phone_start'] or -1))
if __name__=='__main__':run(sys.argv[1])
