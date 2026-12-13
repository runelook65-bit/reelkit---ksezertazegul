import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,glob,os,time
from PIL import Image
torch.set_num_threads(4)
class RDB(nn.Module):
    def __init__(s,nf=64,gc=32):
        super().__init__()
        s.conv1=nn.Conv2d(nf,gc,3,1,1);s.conv2=nn.Conv2d(nf+gc,gc,3,1,1);s.conv3=nn.Conv2d(nf+2*gc,gc,3,1,1)
        s.conv4=nn.Conv2d(nf+3*gc,gc,3,1,1);s.conv5=nn.Conv2d(nf+4*gc,nf,3,1,1);s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        x1=s.l(s.conv1(x));x2=s.l(s.conv2(torch.cat((x,x1),1)));x3=s.l(s.conv3(torch.cat((x,x1,x2),1)))
        x4=s.l(s.conv4(torch.cat((x,x1,x2,x3),1)));x5=s.conv5(torch.cat((x,x1,x2,x3,x4),1));return x5*0.2+x
class RRDB(nn.Module):
    def __init__(s,nf=64):
        super().__init__();s.rdb1=RDB(nf);s.rdb2=RDB(nf);s.rdb3=RDB(nf)
    def forward(s,x):return s.rdb3(s.rdb2(s.rdb1(x)))*0.2+x
class Net(nn.Module):
    def __init__(s,nf=64,nb=23):
        super().__init__()
        s.conv_first=nn.Conv2d(3,nf,3,1,1);s.body=nn.Sequential(*[RRDB(nf) for _ in range(nb)])
        s.conv_body=nn.Conv2d(nf,nf,3,1,1);s.conv_up1=nn.Conv2d(nf,nf,3,1,1);s.conv_up2=nn.Conv2d(nf,nf,3,1,1)
        s.conv_hr=nn.Conv2d(nf,nf,3,1,1);s.conv_last=nn.Conv2d(nf,3,3,1,1);s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        f=s.conv_first(x);f=f+s.conv_body(s.body(f))
        f=s.l(s.conv_up1(F.interpolate(f,scale_factor=2,mode='nearest')))
        f=s.l(s.conv_up2(F.interpolate(f,scale_factor=2,mode='nearest')))
        return s.conv_last(s.l(s.conv_hr(f)))
m=Net();sd=torch.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','models','RealESRGAN_x4plus.pth'),map_location='cpu');sd=sd.get('params_ema',sd.get('params',sd));m.load_state_dict(sd);m.eval()
def up(img,tile=160,pad=10):
    x=torch.from_numpy(np.asarray(img.convert('RGB'),dtype=np.float32)/255).permute(2,0,1)[None]
    _,_,H,W=x.shape;out=torch.zeros(1,3,H*4,W*4)
    for y in range(0,H,tile):
        for xx in range(0,W,tile):
            y0,x0=max(y-pad,0),max(xx-pad,0);y1,x1=min(y+tile+pad,H),min(xx+tile+pad,W)
            with torch.no_grad():o=m(x[:,:,y0:y1,x0:x1])
            oy,ox=(y-y0)*4,(xx-x0)*4;h,w=min(tile,H-y)*4,min(tile,W-xx)*4
            out[:,:,y*4:y*4+h,xx*4:xx*4+w]=o[:,:,oy:oy+h,ox:ox+w]
    a=(out[0].clamp(0,1).permute(1,2,0).numpy()*255+.5).astype(np.uint8);return Image.fromarray(a)
pdir=os.path.abspath(sys.argv[1]);A=os.path.join(pdir,'assets');os.makedirs(A+'/photos_hd',exist_ok=True)
for f in sorted(glob.glob(A+'/photos/*')):
    n=os.path.splitext(os.path.basename(f))[0];o=f'{A}/photos_hd/{n}.jpg'
    if os.path.exists(o): continue  # cached
    im=Image.open(f);t=time.time()
    r=im.convert('RGB') if max(im.size)>=1900 else up(im)
    L=max(r.size)
    if L>2560 or (L<2560 and max(im.size)<1900): r=r.resize((round(r.width*2560/L),round(r.height*2560/L)),Image.LANCZOS)
    r.save(o,quality=95);print(n,im.size,'->',r.size,round(time.time()-t),'s',flush=True)
