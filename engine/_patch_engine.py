import re
s=open('engine_src_v20.html').read()
def rep(a,b,cnt=1):
    global s
    assert s.count(a)==cnt,(s.count(a),a[:70]);s=s.replace(a,b)
def cut(a,b,new=''):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
# --- header / globals
cut("// ---- shot engine (beat-synced multi-crop) ----","let SHOTS=[];","""// ---- timeline-driven globals (filled by setTimeline) ----
let TL=null,PRJ={},GL0=1e9,GL1=1e9,EOC=1e9,EC=1e9,HERO0=0,HERO1=1e9,HFADE=1e9,HB=0.244;
let LY0=1e9,LY1=1e9,SHIFT=0,SONG_OFF=0,SOFF=0,BEATS_SONG=[],LYT=[],LYC=[],BW=new Set(),CUES=[],HOOKU=null;
function setBeats(b){BEATS_SONG=b}
function setTimeline(tl){
  TL=tl;PRJ=tl.project;BEATS_SONG=tl.beats;CUES=tl.cues;HB=tl.hb;
  GL0=tl.glitch?tl.glitch[0]:1e9;GL1=tl.glitch?tl.glitch[1]:1e9;EC=tl.ec;EOC=tl.eoc;HERO0=tl.hero0;HERO1=tl.hero1;HFADE=tl.hfade;
  const L=tl.lyric;if(L){LY0=L.start;LY1=L.start+L.dur;SHIFT=L.dur;SONG_OFF=L.song_start-L.start;LYT=L.lines;LYC=L.crops}
  SOFF=tl.soff;HOOKU=tl.hook_underlay;
  BW=new Set(tl.photos.map((p,i)=>p.bw?i:-1).filter(i=>i>=0));
  const ph=PRJ.phone||{};
  document.getElementById('pdate').textContent=ph.date||'';document.getElementById('ptime').textContent=ph.time||'';
  document.getElementById('ptitle').textContent=ph.title||'';document.getElementById('psub').textContent=ph.sub||'';
  document.getElementById('pt0').textContent=ph.t0||'0:17';document.getElementById('pt1').textContent=ph.t1||'-7:30';
}
const songOf=vt=>vt<LY0?vt+SOFF:vt+SHIFT+SONG_OFF;
""")
cut("let SHOTS=[];","const BW=new Set([8,9,10,11]);","""function buildShots(){}
function buildCues(){}
""")
rep("const BW=new Set([8,9,10,11]);\n","")
# photoLayer: glitch only
cut("function photoLayer(t){","// hook underlay:","""function photoLayer(t){
  if(!PHOTOS.length||t<TL.cue_start||t>=EOC)return;
  if(t>=GL0&&t<GL1){
    const seq=TL.glitch_seq;
    const k=Math.floor((t-GL0)/HB);
    drawCrop(seq[k%seq.length],((t-GL0)%HB)/HB,1,0,(rnd(k)-0.5)*36);return;
  }
}
""")
rep("""  if(!PHOTOS.length||t<0.5||t>=3.7)return;
  const a=sm((t-0.5)/1.6)*0.5,b=(1-sm((t-0.5)/3.0))*18;
  ctx.save();ctx.filter=`blur(${b}px)`;drawCrop([10,0.66,0.38,1.5,1.8],(t-0.5)/3.2,a);ctx.restore();""",
"""  if(!PHOTOS.length||!HOOKU||t<0.5||t>=TL.cue_start-0.2)return;
  const a=sm((t-0.5)/1.6)*0.5,b=(1-sm((t-0.5)/3.0))*18;
  ctx.save();ctx.filter=`blur(${b}px)`;drawCrop(HOOKU,(t-0.5)/3.2,a);ctx.restore();""")
# lyric scene
cut("const LYC=[[0,","function lyricScene(t){","")
cut("function lyricScene(t){","  ctx.fillStyle='#000';ctx.fillRect(0,0,W,H);\n  drawCrop(crop,p,1,0.045","""function lyricScene(t){
  phoneHide();
  const bt=BEATS_SONG.map(b=>b-SONG_OFF).filter(b=>b>=LY0-0.01&&b<=LY1+0.5);
  let ki=0;for(let i=0;i<bt.length;i++)if(bt[i]<=t)ki=i;
  const dt=t-bt[ki];
  let crop,p;
  const fixed=LYT.find(l=>l.crop&&t>=l.t0&&t<l.t1);
  if(fixed){crop=fixed.crop;p=(t-fixed.t0)/(fixed.t1-fixed.t0)}
  else{const sIdx=Math.floor(ki/2);crop=LYC[sIdx%LYC.length];p=((ki%2)*0.488+dt)/0.976}
""")
rep("  for(const [a,b,en,tr,big] of LYT){\n    if(t>=a&&t<b){","  for(const {t0:a,t1:b,en,tr,big} of LYT){\n    if(t>=a&&t<b){")
# cues
cut("const CUES0=[","function lastBeatDt","")
rep("badge(25.2);","badge(LY0);")
rep("if(!PHOTOS.length||t<3.6||t>=EOC){phoneHide();return}","if(!PHOTOS.length||t<TL.cue_start||t>=EOC){phoneHide();return}")
# phone texts/art
rep("document.getElementById('pscreen').style.backgroundImage=`url(${PHOTO_URLS[4]})`;","const art=PHOTO_URLS[TL.phone_art]||PHOTO_URLS[0];document.getElementById('pscreen').style.backgroundImage=`url(${art})`;")
rep("document.getElementById('pthumb').style.backgroundImage=`url(${PHOTO_URLS[4]})`;","document.getElementById('pthumb').style.backgroundImage=`url(${art})`;")
# cover
cut("function renderCover(){","function setWords(w){","""function renderCover(){
  const c=PRJ.cover||{};
  ctx.fillStyle='#000';ctx.fillRect(0,0,W,H);
  if(c.crop)drawCrop(c.crop,0,1);
  const g=ctx.createLinearGradient(0,700,0,1700);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.85)');ctx.fillStyle=g;ctx.fillRect(0,700,W,1000);ctx.fillStyle='rgba(0,0,0,.85)';ctx.fillRect(0,1700,W,H-1700);
  if(c.kicker)boxText(c.kicker,W/2,200,34,{color:'#e7d9ff',track:6,weight:700});
  (c.lines||[]).forEach((l,i)=>boxText(l.text,W/2,1210+i*190,230,{serif:true,color:l.color||'#fff'}));
}
""")
# hero + highlight words
rep("hlWords:['Kevin','Parker']","hlWords:PRJ.hl_words")
rep("hlWords:PRJ.hl_words}","hlWords:(PRJ.hl_words&&PRJ.hl_words.length)?PRJ.hl_words:null}")
# badge/brand/CTA
cut("function badge(t){","// ---------- scene overlays","""function badge(t){
  if(t<1.6||t>EC-0.4||!PRJ.brand)return;
  const a=sm((t-1.6)/0.5)*0.92;
  ctx.save();ctx.globalAlpha=a;ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.font='italic 400 54px "Instrument Serif",Georgia,serif';ctx.letterSpacing='2px';
  ctx.shadowColor='rgba(0,0,0,.55)';ctx.shadowBlur=14;ctx.fillStyle='#fff';ctx.fillText(PRJ.brand,930,150);
  ctx.shadowBlur=0;ctx.fillStyle='rgba(255,255,255,.7)';ctx.fillRect(900,182,60,2);
  ctx.restore();
}

""")
rep("ctx.fillText('cicero',540,900);","ctx.fillText(PRJ.brand||'',540,900);")
rep("ctx.fillText('Kaydet. Direndiğin biri aklına gelirse gönder.',540,1100);","ctx.fillText(PRJ.cta||'',540,1100);")
# render(): remove legacy scene blocks, keep glitch tear; add dissolves
i=s.index("  if(PHOTOS.length){hookUnderlay(t);cueLayer(t)}")
j=s.index("  // caption except hook when overlays")
s=s[:i]+"""  if(PHOTOS.length){hookUnderlay(t);cueLayer(t)}
  if(glitch){
    const seed=Math.floor(t*14);
    for(let i=0;i<9;i++){
      const y=Math.floor(rnd(seed*3+i)*H),h=20+Math.floor(rnd(seed*7+i)*120),dx=(rnd(seed*11+i)-0.5)*220;
      ctx.drawImage(cv,0,y,W,h,dx,y,W,h);
    }
    ctx.globalCompositeOperation='screen';
    for(let i=0;i<4;i++){
      const y=rnd(seed*5+i)*H;ctx.fillStyle=['rgba(255,0,80,.25)','rgba(0,220,255,.22)','rgba(255,255,0,.15)','rgba(120,80,255,.25)'][i];
      ctx.fillRect(0,y,W,10+rnd(seed*13+i)*50);
    }
    ctx.globalCompositeOperation='source-over';
  }
  for(const d of (TL.dissolves||[])){
    if(t>=d.t0&&t<d.t1){
      const u=(t-d.t0),dur=d.t1-d.t0;
      const a=1-sm((u-dur*0.55)/(dur*0.3)),p=sm(u/0.5),bl=sm((u-dur*0.25)/(dur*0.45))*16;
      d.lines.forEach((ln,i)=>boxText(ln,W/2,740+i*170,200,{serif:true,alpha:p*a,blur:bl}));
    }
  }
"""+s[j:]
rep("  if(tReal>=LY1)t=tReal-SHIFT;\n  const glitch=(t>=GL0&&t<GL1);","  if(tReal>=LY1)t=tReal-SHIFT;\n  const glitch=(t>=GL0&&t<GL1);")
rep("const TOTAL=55;","const TOTAL=55;")
rep("window.setWarp=setWarp;window.timing=()=>({GL0,GL1,EC,P:CUES.find(c=>c[2]==='phone')[0],cues:CUES.map(c=>[c[0],c[1],c[2]])});","window.setTimeline=setTimeline;")
rep("const hero=(i<9)||(i>=w.length-9);","const hero=(i<HFIRST)||(i>=w.length-HLAST);")
rep("let TL=null,PRJ={},","let HFIRST=9,HLAST=9;let TL=null,PRJ={},")
rep("  SOFF=tl.soff;HOOKU=tl.hook_underlay;","  SOFF=tl.soff;HOOKU=tl.hook_underlay;HFIRST=tl.hero_n[0];HLAST=tl.hero_n[1];")
open('engine.html','w').write(s)
print('patched',len(s))
