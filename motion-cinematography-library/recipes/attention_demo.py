"""Original synthetic demonstrations. Requires Pillow and ffmpeg on PATH.
Run: python attention_demo.py --out ./demo-output
All clips are silent technical examples, not publication-ready films.
"""
import argparse, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops
W,H,FPS,N=640,360,24,144

def ease(t):
    t=max(0,min(1,t)); return t*t*(3-2*t)
def plane(): return Image.new("RGBA",(W,H),(0,0,0,0))
def text(d,xy,s,fill=(245,240,226,255)): d.text(xy,s,fill=fill)
def scene():
    bg=Image.new('RGBA',(W,H),(28,47,62,255)); d=ImageDraw.Draw(bg)
    for y in range(H):
        a=y/H; d.line((0,y,W,y),fill=(int(27+65*a),int(43+48*a),int(61+35*a),255))
    d.ellipse((475,48,545,118),fill=(230,179,101,255)); d.polygon([(0,204),(135,112),(285,204),(425,135),(640,209),(640,360),(0,360)],fill=(71,99,96,255))
    d.polygon([(0,245),(180,202),(380,225),(640,199),(640,360),(0,360)],fill=(53,78,72,255))
    far=plane(); d=ImageDraw.Draw(far); d.rectangle((380,130,535,242),fill=(198,172,126)); d.polygon([(365,135),(458,79),(550,135)],fill=(75,62,66)); d.rectangle((435,177,478,242),fill=(94,62,48)); d.rectangle((397,155,424,182),fill=(244,198,107)); d.rectangle((490,155,517,182),fill=(244,198,107));
    near=plane(); d=ImageDraw.Draw(near); d.ellipse((44,272,263,327),fill=(25,42,44,180)); d.polygon([(65,172),(244,172),(264,195),(264,297),(65,297)],fill=(164,113,65)); d.rounded_rectangle((74,160,250,282),radius=7,fill=(238,219,176)); d.line((162,165,162,276),fill=(119,83,53),width=3)
    for y in range(182,267,15): d.line((87,y,149,y),fill=(146,128,104),width=2); d.line((176,y,237,y),fill=(146,128,104),width=2)
    return bg,far,near
BG,FAR,NEAR=scene()
def light(im,strength):
    # soft motivated highlight, multiplicative low-key field with no text present
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m); d.ellipse((185,-85,805,415),fill=255); m=m.filter(ImageFilter.GaussianBlur(70))
    dark=Image.blend(im,Image.new('RGBA',(W,H),(9,16,27,255)),.46*strength)
    warm=Image.blend(im,Image.new('RGBA',(W,H),(255,194,100,255)),.19*strength)
    return Image.composite(warm,dark,m)
def focus_frame(i,kind):
    t=i/(N-1); a=ease((t-.25)/.5); z=0 if kind=='lighting' else a
    out=BG.copy(); out.alpha_composite(FAR.filter(ImageFilter.GaussianBlur(7*(1-z))) if kind=='focus' else FAR); out.alpha_composite(NEAR.filter(ImageFilter.GaussianBlur(7*z)) if kind=='focus' else NEAR)
    if kind=='lighting': out=light(out,a)
    d=ImageDraw.Draw(out); d.rectangle((0,0,W,32),fill=(13,23,34,255)); text(d,(15,10),'FOCUS TRANSFER: ledger to building' if kind=='focus' else 'LIGHTING: flat to directional atmosphere'); text(d,(15,337),'Synthetic illustration | captions remain sharp'); return out.convert('RGB')
def motif_frame(i):
    t=i/(N-1); out=Image.new('RGB',(W,H),(17,25,36)); d=ImageDraw.Draw(out); x,y=320,172; r=75; colors=['#1e7bff','#d51bff','#ff6a00','#a9afb8']; phase=min(2,int(t*3)); local=t*3-phase
    # fixed geometry preserves identity; actual motion indicates state change.
    if phase==0:
        d.rectangle((288,155,352,206),fill='#d7bb8a'); d.polygon([(280,155),(320,125),(360,155)],fill='#86664b'); label='LENS: see an asset differently'; offset=0; gap=4
    elif phase==1:
        offset=local*320; gap=4; label='CYCLE: reinforcing activity';
        for k in range(4):
            a=math.radians(offset+k*90); px=x+110*math.cos(a); py=y+110*math.sin(a); d.ellipse((px-9,py-9,px+9,py+9),fill=colors[k])
    else:
        offset=0; gap=30; label='PROPOSED: not yet connected'; d.text((316,165),'?',fill='white')
    for k,c in enumerate(colors): d.arc((x-r,y-r,x+r,y+r),start=offset+k*90+gap/2,end=offset+(k+1)*90-gap/2,fill=c,width=11)
    d.text((15,12),'SEMANTIC MOTIF: behaviour carries meaning',fill='white'); d.text((15,334),label,fill='white'); return out

def render(out,kind,func):
    file=out/(kind+'.mp4'); cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','20',str(file)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(N): proc.stdin.write(func(i).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError(f'encode failed: {kind}')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
    print(file)
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--out',type=Path,required=True); a=parser.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    render(a.out,'focus',lambda i:focus_frame(i,'focus')); render(a.out,'lighting',lambda i:focus_frame(i,'lighting')); render(a.out,'motif',motif_frame)
