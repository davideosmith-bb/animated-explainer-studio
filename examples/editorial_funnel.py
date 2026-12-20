"""Silent 9:16 component test. Run with Python, Pillow, NumPy and FFmpeg."""
import sys, json, subprocess, random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from functools import lru_cache
W,H=720,1280
ink='#152529'
red='#b5321f'
lime='#d2fa49'
paper='#fffcf1'
@lru_cache(None)
def font(size,mono=False):
    for name in (['DejaVuSansMono-Bold.ttf','courbd.ttf'] if mono else ['Oswald_700Bold.ttf','/usr/share/fonts/truetype/artifacts/oswald/Oswald_700Bold.ttf','DejaVuSans-Bold.ttf','arialbd.ttf']):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    raise RuntimeError('Supply a bold sans and mono font in font()')
def label(d,x,y,s,n,width,c=ink,mono=False,anchor='mm'):
    while d.textlength(s,font(n,mono))>width:
        n-=1
        if n<16:raise ValueError('Shorten '+s)
    d.text((x,y),s,font=font(n,mono),anchor=anchor,fill=c)
def ease(x):return 1-(1-max(0,min(1,x)))**3
def base(data):
    grain=np.random.default_rng(42).normal(0,5,(H,W,1))
    im=Image.fromarray(np.clip(grain+[239,232,215],0,255).astype('uint8'))
    d=ImageDraw.Draw(im)
    d.line((62,110,648,110),ink,4)
    label(d,64,142,data['series'],23,370,ink,True,'lm')
    d.rectangle((458,120,648,165),red)
    label(d,553,142,'CASE  /  01',20,165,paper,True)
    label(d,350,231,data['title'],72,582)
    d.line((62,300,648,300),ink,2)
    for i in range(2):
        r=random.Random(37+i)
        pts=[(70,661),(297,907),(297,953),(403,953),(403,907),(630,661)]
        d.line([(x+r.randrange(-2,3),y+r.randrange(-2,3)) for x,y in pts],ink,3)
        d.ellipse((70+i,643+i,630,679),outline=ink,width=3)
    d.line((62,1105,648,1105),ink,2)
    label(d,350,1136,data['source'],21,570,ink,True)
    return im
def strip(i,row):
    im=Image.new('RGBA',(522,68),paper)
    d=ImageDraw.Draw(im)
    for x in (14,508):
        for y in (11,34,57):d.ellipse((x-4,y-4,x+4,y+4),'#cec7b5')
    label(d,34,32,'%02d'%(i+1),22,40,red,True,'lm')
    label(d,92,31,row[0],30,298,ink,False,'lm')
    d.rectangle((402,6,488,61),ink)
    label(d,445,32,str(row[1]),32,78,paper)
    return im.rotate([-1.6,.7,-.6,1.2][i],expand=True,resample=Image.Resampling.BICUBIC)
def render(data,out):
    rows=data['steps']
    if len(rows)!=4 or any(type(n)!=int or n<0 or n>9999 for _,n in rows) or not rows[0][1] or any(a[1]<b[1] for a,b in zip(rows,rows[1:])):raise ValueError('Need four cumulative counts, first positive, all descending or equal, max 9999')
    bg=base(data)
    cards=[strip(i,row) for i,row in enumerate(rows)]
    proc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    try:
        for frame in range(288):
            t=frame/24
            im=bg.copy()
            d=ImageDraw.Draw(im)
            for i,card in enumerate(cards):
                u=t-2.5*i
                if u<0:break
                x=90+int((1-ease(u/.54))*700*(-1)**i)
                y=318+i*79-int(12*(1-ease(u/.65)))
                shadow=Image.new('RGBA',card.size,(20,18,10,45))
                im.paste(shadow,(x+5,y+6),card.getchannel('A').point(lambda v:v//5))
                im.paste(card,(x,y),card)
            k=min(3,int((t-.55)//2.5))
            if k>=0:
                n=rows[k][1]
                p=ease((t-.55-2.5*k)/.35)
                label(d,350,772+int((1-p)*30),str(n),int(66+69*p),205,red if k==3 else ink)
                d.rectangle((303,912,397,948),ink)
                label(d,350,930,'LEFT',20,80,paper,True)
                w=int(546*n/rows[0][1])
                d.rectangle((77,983,623,998),'#c7bfae')
                if w:d.rectangle((77,983,76+w,998),red)
                if t>=9.35:
                    d.rectangle((66,1020,66+int(568*ease((t-9.35)/.38)),1081),lime)
                    label(d,350,1047,data['finding'].format(final=n,total=rows[0][1]),33,540)
                else:label(d,350,1049,f'{n} OF {rows[0][1]} {data["unit"]}',28,540,ink,True)
            proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoding failed')
if __name__=='__main__':
    render(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')),sys.argv[2])
