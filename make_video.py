import csv,io,sys,os,math,random,subprocess,wave,json,chess,chess.svg,cairosvg
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS,D=1080,1920,30,25
S=124; X0,Y0=(W-8*S)//2+12,470
F=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s)
def piece(p):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=chess.svg.piece(p).encode(),output_width=S,output_height=S))).convert("RGBA")
def pick():
    used=set(os.environ.get("USED","").split())
    pool=[]
    for r in csv.reader(sys.stdin):
        if len(r)<8 or r[0]=="PuzzleId" or "puzzle-"+r[0] in used: continue
        if not (1200<=int(r[3])<=1800 and int(r[5])>=90 and int(r[6])>=1000 and "mateIn2" in r[7].split()): continue
        b=chess.Board(r[1]); ms=[chess.Move.from_uci(u) for u in r[2].split()]
        b.push(ms[0]); start=b.copy(); ok=len(ms)==4
        for m in ms[1:]:
            if not ok or m not in b.legal_moves or m.promotion or b.is_castling(m) or b.is_en_passant(m): ok=False; break
            b.push(m)
        if ok and b.is_checkmate(): pool.append((r[0],start,ms[1:]))
        if len(pool)>=500: break
    return random.choice(pool)
PID,b,sol=pick()
side="White" if b.turn else "Black"
IM={p.symbol():piece(p) for p in b.piece_map().values()}
FL=b.turn
xy=lambda sq:(X0+(chess.square_file(sq) if FL else 7-chess.square_file(sq))*S,Y0+(7-chess.square_rank(sq) if FL else chess.square_rank(sq))*S)
def text(d,y,t,s,c="white"):
    while d.textlength(t,font=F(s))>W-60: s-=2
    d.text((W/2,y),t,font=F(s),fill=c,anchor="mm")
base=Image.new("RGBA",(W,H),(32,40,70,255)); d=ImageDraw.Draw(base)
for r in range(8):
    for f in range(8):
        d.rectangle([X0+f*S,Y0+r*S,X0+f*S+S-1,Y0+r*S+S-1],fill=(240,217,181) if (r+f)%2==0 else (181,136,99))
    d.text((X0-28,Y0+r*S+S/2),str(8-r if FL else r+1),font=F(32),fill="white",anchor="mm")
    d.text((X0+r*S+S/2,Y0+8*S+30),("abcdefgh" if FL else "hgfedcba")[r],font=F(32),fill="white",anchor="mm")
text(d,230,side+" to play,",76); text(d,330,"mate in 2!",92,(255,210,70))
tmp=b.copy(); MV=[]
for i,m in enumerate(sol):
    san=tmp.san(m); tmp.push(m)
    MV.append((15.5+i*2.8,chess.square_name(m.from_square),chess.square_name(m.to_square),(["1. ","1... ","2. "] if b.turn else ["1... ","2. ","2... "])[i]+san))
DUR=0.9
random.seed(1)
conf=[(random.uniform(0,W),random.uniform(-600,0),random.choice([(255,210,70),(90,200,220),(240,110,140)]),random.uniform(350,600)) for _ in range(60)]
def frame(t):
    img=base.copy(); pos={s:p.symbol() for s,p in b.piece_map().items()}
    moving=None; spot=None; cap=None
    for st,a,z,label in MV:
        a,z=chess.parse_square(a),chess.parse_square(z)
        if t<st: continue
        k=min(1,(t-st)/DUR); cap=label
        sym=pos.pop(a)
        (x1,y1),(x2,y2)=xy(a),xy(z)
        if k<1:
            e=k*k*(3-2*k)
            x,y=x1+(x2-x1)*e, y1+(y2-y1)*e
            moving=(sym,int(x),int(y-130*math.sin(math.pi*k)))
            spot=(x+S/2,y-130*math.sin(math.pi*k)+S/2)
        else:
            pos[z]=sym; moving=None; spot=(x2+S/2,y2+S/2)
    if spot:
        sh=Image.new("L",(W,H),0); sd=ImageDraw.Draw(sh)
        sd.rectangle([X0,Y0,X0+8*S,Y0+8*S],fill=90)
        cx,cy=spot; sd.ellipse([cx-105,cy-105,cx+105,cy+105],fill=0)
        sh=sh.filter(ImageFilter.GaussianBlur(14))
        dark=Image.new("RGBA",(W,H),(0,0,20,255)); dark.putalpha(sh); img.alpha_composite(dark)
        ImageDraw.Draw(img).ellipse([cx-90,cy-90,cx+90,cy+90],outline=(255,225,110),width=6)
    for s,sym in pos.items(): img.alpha_composite(IM[sym],xy(s))
    if moving: img.alpha_composite(IM[moving[0]],moving[1:])
    d=ImageDraw.Draw(img)
    if t<15:
        text(d,1600,"Can you find it?",64)
        d.arc([W/2-90,1660,W/2+90,1840],-90,-90+360*(1-t/15),fill=(255,210,70),width=14)
        text(d,1750,str(math.ceil(15-t)),72)
    elif cap: text(d,1610,cap,60,(255,210,70))
    if t>=22.6:
        text(d,1720,"Did you solve it?",54); text(d,1800,"Follow for more puzzles!",54)
    if t>=22:
        for x,y,c,v in conf:
            yy=y+v*(t-22)
            if 0<yy<H: d.rectangle([x,yy,x+12,yy+18],fill=c)
    return img.convert("RGB")
# audio
SR=44100; au=np.zeros(SR*D)
def add(t,sig):
    i=int(t*SR); n=min(len(sig),len(au)-i); au[i:i+n]+=sig[:n]
def note(f,dur,vol,dec):
    x=np.arange(int(dur*SR))/SR
    return vol*np.sin(2*np.pi*f*x)*np.exp(-x*dec)*np.minimum(1,x*200)
mel=[523,659,784,659,587,698,880,698,523,659,784,1047,988,784,659,587]
for i in range(int(D/0.4)):
    add(i*0.4,note(mel[i%16],0.5,0.07,6))
    if i%4==0: add(i*0.4,note([131,147,131,196][(i//4)%4],1.4,0.09,2))
for n,(st,*_) in enumerate(MV):
    add(st,note(400,0.15,0.12,20))
    t=st+DUR
    add(t,note(110,0.35,0.6,12)+note(880,0.35,0.25,14))
    if n==2:
        for j,f in enumerate([523,659,784,1047]): add(t+0.2+j*0.13,note(f,0.9,0.25,3))
au=np.clip(au,-1,1)
with wave.open("a.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((au*32767).astype(np.int16).tobytes())
p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","a.wav","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-shortest","short.mp4"],stdin=subprocess.PIPE)
still=None
for i in range(FPS*D):
    p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close(); print(p.wait())
open("id.txt","w").write(PID)
