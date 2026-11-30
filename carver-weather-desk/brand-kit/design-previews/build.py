"""Build the six silent Carver motion samples from the November 25 reporting."""
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

OUT = Path(__file__).resolve().parent
KIT = OUT.parent
REPO = KIT.parents[1]
EP = KIT.parent / 'episodes/2026-11-25-carver-parade-and-return-storm'
TIDES = REPO/'episodes/2026-11-25-iwn-thanksgiving-noreaster-east-coast/research'
W,H,FPS,SECONDS = 960,540,24,7
N = FPS*SECONDS
WHITE,SKY,STEEL,AMBER,RED = '#F4F7FB','#5CC8FF','#AEC0D5','#FFB51F','#D7192F'
NAMES = ['Forecast Clock','Field Report','Route Briefing','The Deciding Number','Two Places','Forecast Update']
SLUGS = [name.lower().replace(' ','-') for name in NAMES]
fontfiles={'h':'BarlowCondensed-ExtraBold.ttf','m':'BarlowCondensed-SemiBold.ttf','b':'Inter-Variable.ttf'}

@lru_cache(None)
def font(size,family):
    return ImageFont.truetype(str(KIT/'fonts'/fontfiles[family]),size)

def label(draw,xy,txt,size=20,fill=WHITE,fam='m',anchor='la'):
    draw.text(xy,txt,font=font(size,fam),fill=fill,anchor=anchor,stroke_width=0)

def ease(t,start,dur):
    p=min(1,max(0,(t-start)/dur))
    return p*p*(3-2*p)

def pipeframes(path,w,h,start=0):
    return subprocess.Popen(['ffmpeg','-v','error','-nostdin','-ss',str(start),'-i',str(path),
        '-vf',f'fps={FPS},scale={w}:{h}:force_original_aspect_ratio=increase,format=rgb24,crop={w}:{h}',
        '-frames:v',str(N),'-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE)

def readframe(proc,w,h):
    return Image.frombytes('RGB',(w,h),proc.stdout.read(w*h*3))

def stroke(d,pts,p,color,width):
    if p<=0:return
    lengths=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
    travel=sum(lengths)*min(1,p)
    for a,b,length in zip(pts,pts[1:],lengths):
        v=min(1,travel/length); dest=tuple(round(x+(y-x)*v) for x,y in zip(a,b))
        d.line([a,dest],fill=color,width=width)
        travel-=length
        if travel<=0: break

y,x=np.mgrid[0:H,0:W]; intensity=np.clip(1-np.sqrt(((x-800)/1030)**2+((y-180)/660)**2),0,1)
BG=Image.fromarray((np.array([7,18,38])+intensity[:,:,None]*np.array([13,34,63])).astype('uint8'))
bd=ImageDraw.Draw(BG)
for i in range(-400,1600,44):bd.line((i,0,i-210,H),fill='#142844')
BUG=Image.open(KIT/'graphics/bug.png').convert('RGBA');BUG=BUG.crop(BUG.getbbox());BUG.thumbnail((154,43))

def mast(im,k,source):
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,58),fill='#09172F')
    im.paste(BUG,(27,10),BUG)
    label(d,(930,30),NAMES[k].upper(),24,WHITE,'m','rm')
    d.rectangle((0,507,W,H),fill='#081428');d.rectangle((0,507,136,510),fill=RED)
    label(d,(28,523),source,14,STEEL,'b','lm')

def overline(d,x,y,s):
    d.rectangle((x,y+4,x+24,y+7),fill=RED)
    label(d,(x+33,y-4),s,21,SKY)

def clock(im,t,host):
    d=ImageDraw.Draw(im)
    overline(d,42,88,'MANHATTAN  /  THANKSGIVING DAY')
    label(d,(39,118),'When will the',60,WHITE,'h')
    label(d,(39,177),'strongest wind arrive?',60,WHITE,'h')
    pos=round(965-292*ease(t,.05,.65));im.paste(host,(pos,86))
    d.rectangle((pos,86,pos+83,89),fill=RED)
    d.line((73,314,870,314),fill='#344C6A',width=4)
    d.line((73,314,73+797*ease(t,.75,3.6),314),fill=SKY,width=6)
    for i,(xp,head,a,b) in enumerate([(76,'8:30 AM','Parade','steps off'),(440,'AFTERNOON','Strongest winds','develop'),(820,'EVENING','Heaviest rain','expected')]):
        p=ease(t,.6+1.25*i,.42)
        if p:
            r=round(9*p); d.ellipse((xp-r,314-r,xp+r,314+r),fill=AMBER if i==1 else WHITE)
            align='ma' if i else 'la'; at=xp if i else 52
            label(d,(at,333+10*(1-p)),head,32,AMBER if i==1 else WHITE,'h',align)
            label(d,(at,379),a,21,STEEL,'b',align);label(d,(at,408),b,21,STEEL,'b',align)
    mast(im,0,'Forecast issued Nov 25, 2026   /   NWS New York · Macy’s   /   Local time')

geo=json.loads((KIT/'geo/us-states.geojson').read_text())['features']
def map_canvas(center,zoom):
    a=Image.new('RGB',(350,280),'#102D47');d=ImageDraw.Draw(a)
    cx,cy=center
    def pr(lon,lat):return (175+(lon-cx)*zoom*math.cos(math.radians(cy)),140-(lat-cy)*zoom)
    for feat in geo:
        g=feat['geometry']; polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for poly in polys:
            pts=[pr(*v[:2]) for v in poly[0]]
            d.polygon(pts,fill='#284764',outline='#53728D',width=1)
    return a
LOC=map_canvas((-74.10,40.81),120)
def field(im,t,video):
    im.paste(video,(0,0));d=ImageDraw.Draw(im)
    panel=round(978-320*ease(t,2.1,.7));im.paste(LOC.resize((270,207)),(panel,87))
    if panel<960:
        d.rectangle((panel,87,panel+270,92),fill=RED);cx,cy=panel+135,191
        d.ellipse((cx-9,cy-9,cx+9,cy+9),outline=AMBER,width=2);d.ellipse((cx-3,cy-3,cx+3,cy+3),fill=WHITE)
        label(d,(panel+15,249),'EAST RUTHERFORD, NJ',23,WHITE,'h')
    x=round(-600+630*ease(t,.1,.5))
    d.rectangle((x,353,x+414,476),fill='#0A1B38');d.rectangle((x,353,x+6,476),fill=RED)
    label(d,(x+20,365),'MACY’S BALLOONFEST   /   NOV 7, 2026',19,SKY)
    label(d,(x+17,393),'Inside the balloon test',47,WHITE,'h')
    if t>.9:label(d,(x+20,449),'Test flight ahead of the centennial parade',17,STEEL,'b')
    mast(im,1,'Field footage courtesy of Macy’s   /   East Rutherford, New Jersey')

def route(im,t):
    d=ImageDraw.Draw(im)
    overline(d,40,88,'NEW YORK CITY  /  PARADE ROUTE')
    label(d,(40,121),'From the park',56,WHITE,'h');label(d,(40,177),'to Herald Square',56,WHITE,'h')
    label(d,(41,291),'2.5',91,AMBER,'h');label(d,(170,347),'MILES',29,STEEL)
    label(d,(40,424),'Thanksgiving morning',20,WHITE,'b')
    d.rectangle((398,72,933,487),fill='#172D46')
    for gx in range(412,934,34):d.line((gx,73,gx,486),fill='#27415A',width=1)
    for gy in range(85,488,23):d.line((399,gy,932,gy),fill='#27415A',width=1)
    d.rectangle((504,90,655,231),fill='#304D4B');label(d,(555,135),'CENTRAL',17,'#A3C8B7');label(d,(555,155),'PARK',17,'#A3C8B7')
    pts=[(488,114),(488,247),(656,247),(656,403),(613,403)]
    stroke(d,pts,1,'#425B6B',9);stroke(d,pts,ease(t,.28,4.15),AMBER,6)
    for when,(xx,yy),tx,ty,s in [(0,(488,114),417,83,'START'),(1.4,(488,247),407,267,'Columbus Circle'),(2.9,(656,247),679,229,'Sixth Avenue'),(4,(613,403),501,419,'Herald Square')]:
        if t>=when:
            d.ellipse((xx-6,yy-6,xx+6,yy+6),fill=WHITE);label(d,(tx,ty),s,21)
    label(d,(414,459),'ROUTE SCHEMATIC',15,STEEL)
    mast(im,2,'Macy’s Thanksgiving Day Parade   /   November 26, 2026')

def threshold(im,t):
    d=ImageDraw.Draw(im);overline(d,42,88,'BALLOON OPERATING RULES')
    label(d,(41,120),'Can the balloons fly?',57,WHITE,'h')
    label(d,(40,205),'34',130,AMBER,'h');label(d,(179,286),'MPH',37,WHITE,'h')
    label(d,(48,363),'City gust limit',24,WHITE,'b')
    lo,hi=335,898
    X=lambda v:lo+(v-20)*(hi-lo)/30
    for v in range(20,51,5):
        xx=X(v);d.line((xx,274,xx,335),fill='#35506D');label(d,(xx,347),str(v),22,STEEL,'m','ma')
    d.line((lo,315,hi,315),fill=STEEL,width=3)
    if t>.5:
        tx=X(34);d.line((tx,220,tx,336),fill=AMBER,width=3);label(d,(tx,199),'34 MPH LIMIT',21,AMBER,'m','ma')
    p=ease(t,1.35,1.5)
    if p:
        d.rounded_rectangle((X(30),286,X(30)+max(3,(X(40)-X(30))*p),306),radius=6,fill=SKY)
    if t>2.7:label(d,(lo,398),'Morning gust forecast   30–40 mph',24,SKY,'b')
    mast(im,3,'NYC balloon rules · Nov 25 parade forecast   /   Gusts above the limit restrict large balloons')

def compare(im,t):
    d=ImageDraw.Draw(im);overline(d,42,87,'MISSISSIPPI RIVER  /  THANKSGIVING SNOW')
    label(d,(40,116),'What changes across the river?',54,WHITE,'h')
    for i,(city,region,val,col) in enumerate([('St. Louis','MISSOURI','3–9',AMBER),('Belleville','ILLINOIS','3–5',SKY)]):
        x=40+446*i;y=198;w=427;h=269
        card=Image.new('RGB',(w,h),'#16314F' if i==0 else '#1B3755');cd=ImageDraw.Draw(card)
        cd.rectangle((0,0,w,4),fill=col);label(cd,(20,18),region,20,col);label(cd,(19,45),city,41,WHITE,'h')
        label(cd,(17,92),val,80,WHITE,'h');label(cd,(145,145),'inches',24,STEEL,'b')
        for j in range(10):
            xx=25+j*38
            cd.line((xx,213,xx,222),fill=STEEL)
        cd.line((25,215,367,215),fill=STEEL,width=2)
        end=9 if i==0 else 5
        cd.line((25+3*38,215,25+(3+(end-3)*ease(t,1.4,1.4))*38,215),fill=col,width=9)
        label(cd,(20,234),'0',16,STEEL);label(cd,(346,234),'9 in',16,STEEL)
        prog=ease(t,.15+.3*i,.75); reveal=round(w*prog)
        if reveal:
            if i==0:im.paste(card.crop((w-reveal,0,w,h)),(x+w-reveal,y))
            else:im.paste(card.crop((0,0,reveal,h)),(x,y))
    mast(im,4,'NWS St. Louis   /   November 25, 2026 morning forecast   /   Both scales show snowfall in inches')

def gauge_data(kind):
    s=json.loads((TIDES/('8638610-'+kind+'.json')).read_text())
    rec=s.get('data',s.get('predictions'))
    return {r['t']:float(r['v']) for r in rec if '2026-11-25 05:00'<=r['t']<='2026-11-25 07:54' and r['v']}
observed,predicted=gauge_data('water_level'),gauge_data('predictions')
times=sorted(observed.keys()&predicted.keys())
assert abs(observed[times[-1]]-4.12)<.01 and abs(predicted[times[-1]]-2.99)<.01
def update(im,t):
    d=ImageDraw.Draw(im);overline(d,42,88,'NORFOLK, VIRGINIA  /  SEWELLS POINT')
    label(d,(40,119),'The water rose above the tide table',52,WHITE,'h')
    x1,x2,y1,y2=80,620,216,417
    Y=lambda v:y2-v*(y2-y1)/4.5
    for v in (1,2,3,4):
        yy=Y(v);d.line((x1,yy,x2,yy),fill='#36516D');label(d,(62,yy),f'{v} ft',16,STEEL,'m','rm')
    for series,p,col in [(predicted,ease(t,.1,1.35),STEEL),(observed,ease(t,1.5,2),SKY)]:
        pts=[(int(x1+i*(x2-x1)/(len(times)-1)),int(Y(series[key]))) for i,key in enumerate(times)];stroke(d,pts,p,col,4)
    label(d,(x1,426),'5:00 AM',19,STEEL);label(d,(x2,426),'7:54 AM',19,STEEL,'m','ra')
    label(d,(689,205),'TIDE TABLE',21,STEEL);label(d,(685,230),'2.99 ft',50,WHITE,'h')
    if t>1.65:
        label(d,(689,305),'MEASURED',21,SKY);label(d,(684,328),'4.12 ft',64,SKY,'h')
    if t>3.55:label(d,(687,421),'+1.13 ft at 7:54 AM',19,AMBER)
    mast(im,5,'NOAA station 8638610   /   Nov 25, 2026 · EST   /   Feet above mean lower low water')

def build():
    posters=[]
    for k,slug in enumerate(SLUGS):
        output=OUT/(slug+'.mp4')
        encoder=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
        media=None
        if k==0:media=pipeframes(EP/'host/host_box.mp4',248,139,6)
        if k==1:media=pipeframes(EP/'clips/lib/P11_balloonfest.mp4',W,H,2)
        for n in range(N):
            t=n/FPS;im=BG.copy()
            if k==0:clock(im,t,readframe(media,248,139))
            elif k==1:field(im,t,readframe(media,W,H))
            else:[route,threshold,compare,update][k-2](im,t)
            if n==int(4.8*FPS):posters.append(im.copy())
            encoder.stdin.write(im.tobytes())
        encoder.stdin.close();assert encoder.wait()==0
        if media:media.stdout.close();assert media.wait()==0
        print(slug,flush=True)
    sheet=Image.new('RGB',(1464,1320),'#091427');d=ImageDraw.Draw(sheet)
    for i,im in enumerate(posters):
        col,row=i%2,i//2; xx=14+col*727;yy=12+row*436
        sheet.paste(im.resize((710,399),Image.Resampling.LANCZOS),(xx,yy+32))
        label(d,(xx+3,yy),NAMES[i],24,'#F4F7FB','m')
    sheet.save(OUT/'Six Carver designs.jpg',quality=94)
    playlist=OUT/'playlist.txt';playlist.write_text('\n'.join("file '"+s+".mp4'" for s in SLUGS),encoding='utf-8')
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(playlist),'-c','copy','-movflags','+faststart',str(OUT/'Six Carver designs.mp4')],check=True)

if __name__=='__main__':build()
