"""Beat analysis: song -> work/analysis.json {beats:[sec], tempo, hb}. Cached."""
import sys,os,numpy as np,librosa
from common import *
def run(pdir,force=False):
    p,pdir,work=load_project(pdir);out=os.path.join(work,'analysis.json')
    if os.path.exists(out) and not force:print('analyze: cached');return
    y,sr=librosa.load(os.path.join(pdir,p['song']['file']),sr=22050,mono=True)
    yp=librosa.effects.percussive(y)
    tempo,beats=librosa.beat.beat_track(y=yp,sr=sr,units='time',tightness=120)
    beats=[round(float(b),4) for b in beats]
    d=np.diff(beats);hb=float(np.median(d))/2
    jdump({'beats':beats,'tempo':float(np.atleast_1d(tempo)[0]),'hb':hb},out);print('analyze: %d beats, %.1f bpm'%(len(beats),float(np.atleast_1d(tempo)[0])))
if __name__=='__main__':run(sys.argv[1],'--force' in sys.argv)
