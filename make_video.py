import csv,io,sys,os,math,random,subprocess,wave,json,chess,chess.svg,cairosvg
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS,D=1080,1920,30,30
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
text(d,70,side+" to play,",76); text(d,170,"mate in 2!",92,(255,210,70))
tmp=b.copy(); MV=[]
for i,m in enumerate(sol):
    san=tmp.san(m); tmp.push(m)
    MV.append((15.5+i*4,chess.square_name(m.from_square),chess.square_name(m.to_square),(["1. ","1... ","2. "] if b.turn else ["1... ","2. ","2... "])[i]+san))
DUR=0.9
def mates(x):
    for m in list(x.legal_moves):
        x.push(m); c=x.is_checkmate(); x.pop()
        if c: return True
    return False
def explain():
    x=b.copy(); out=[]
    me,opp=("White","Black") if x.turn else ("Black","White")
    m=sol[0]; name=chess.piece_name(x.piece_at(m.from_square).piece_type); x.push(m)
    takes=[r for r in x.legal_moves if r.to_square==m.to_square]
    if takes: t=f"Sacrifice! If {opp} takes the {name}, {me} still mates."
    elif x.is_check(): t=f"Check! It forces {opp} to answer right away."
    else: t=f"A quiet move: no check, but mate is now threatened."
    out.append(t)
    n=x.legal_moves.count(); x.push(sol[1])
    out.append(f"{opp} had no other legal move." if n==1 else f"{opp} had {n} legal moves. None could stop mate.")
    m=sol[2]; x.push(m)
    who="Double check" if len(x.checkers())>1 else "Checkmate"
    out.append(f"{who}! No safe square, no block, no capture.")
    k=x.king(x.turn)
    red=[q for q in chess.SquareSet(chess.BB_KING_ATTACKS[k]) if x.color_at(q)!=x.turn]
    return out,red
WHY,RED=explain()
def wrap(d,t,size,width=W-120):
    lines=[""]
    for w in t.split():
        c=(lines[-1]+" "+w).strip()
        if d.textlength(c,font=F(size))>width: lines.append(w)
        else: lines[-1]=c
    return lines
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
    if t>=MV[2][0]+DUR:
        ov=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(ov)
        for q in RED:
            qx,qy=xy(q); od.rectangle([qx+5,qy+5,qx+S-5,qy+S-5],fill=(230,50,60,120),outline=(255,80,80,255),width=4)
        img.alpha_composite(ov)
    for s,sym in pos.items(): img.alpha_composite(IM[sym],xy(s))
    if moving: img.alpha_composite(IM[moving[0]],moving[1:])
    img.paste(band(t),(0,220))
    d=ImageDraw.Draw(img)
    if t<15:
        text(d,1600,"Can you find it?",64)
        d.arc([W/2-90,1660,W/2+90,1840],-90,-90+360*(1-t/15),fill=(255,210,70),width=14)
        text(d,1750,str(math.ceil(15-t)),72)
    elif cap:
        i=sum(t>=m[0] for m in MV)-1
        if t<27.5 and t>=MV[i][0]+DUR:
            for n,line in enumerate(wrap(d,WHY[i],44)): text(d,1680+n*60,line,44)
    if t>=27.5:
        text(d,1720,"Did you solve it?",54); text(d,1800,"Follow for more puzzles!",54)
    if t>=24.4:
        for x,y,c,v in conf:
            yy=y+v*(t-24.4)
            if 0<yy<H: d.rectangle([x,yy,x+12,yy+18],fill=c)
    return img.convert("RGB")
rnd=random.Random(PID)
def animal(kind):
    im=Image.new("RGBA",(300,300)); d=ImageDraw.Draw(im); K=(40,30,40)
    E=lambda x,y,rx,ry,c: d.ellipse([x-rx,y-ry,x+rx,y+ry],fill=c,outline=K,width=6)
    col={"cat":(255,170,80),"bunny":(245,240,245),"frog":(120,210,100),"chick":(255,220,70),"panda":(250,250,250),"bear":(190,130,90)}[kind]
    if kind=="cat":
        for x in (80,220): d.polygon([(x-45,135),(x,40),(x+45,135)],fill=col,outline=K,width=6)
    if kind=="bunny":
        for x in (110,190): E(x,75,28,70,col); E(x,80,12,45,(255,170,190))
    if kind in ("panda","bear"):
        for x in (75,225): E(x,95,40,40,K if kind=="panda" else col)
    if kind=="frog":
        for x in (95,205): E(x,95,45,45,col)
    E(150,180,110,100,col)
    if kind=="panda":
        for x in (105,195): E(x,162,32,36,K)
    for x in (108,192):
        y=95 if kind=="frog" else 162
        E(x,y,17,20,K); d.ellipse([x-2,y-12,x+9,y-1],fill="white")
    for x in (75,225): d.ellipse([x-20,195,x+20,217],fill=(255,130,150))
    if kind=="chick":
        d.polygon([(122,190),(178,190),(150,232)],fill=(255,140,40),outline=K,width=6)
        d.line([(150,80),(135,45),(155,80),(172,48)],fill=K,width=7)
    else:
        if kind!="frog": E(150,197,14,10,K)
        d.arc([110,190,150,232],20,160,fill=K,width=6); d.arc([150,190,190,232],20,160,fill=K,width=6)
    return im.resize((140,140),Image.LANCZOS)
KINDS=rnd.sample(["cat","bunny","frog","chick","panda","bear"],4)
IC=[animal(k) for k in KINDS]
# animasyonlu hayvan seridi (her bulmacada farkli)
BH=230
ACC=rnd.choice([(255,210,70),(90,200,220),(240,110,140),(140,220,120),(190,150,255)])
PH=[rnd.random() for _ in range(4)]
STARS=[(rnd.uniform(20,W-20),rnd.uniform(15,BH-15),rnd.random()*6) for _ in range(18)]
def band(t):
    im=Image.new("RGBA",(W,BH),(32,40,70,255)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([20,8,W-20,BH-8],40,fill=(45,56,98),outline=ACC,width=5)
    for x,y,p in STARS:
        r=2+3*max(0,math.sin(t*2+p)); d.ellipse([x-r,y-r,x+r,y+r],fill=ACC)
    for i,ic in enumerate(IC):
        u=(t*1.1+PH[i])%1; j=math.sin(math.pi*u)          # ziplama
        x=170+i*247+35*math.sin(t*1.3+PH[i]*6); y=75-50*j
        d.ellipse([x-45+20*j,192,x+45-20*j,208],fill=(25,32,58))
        p=ic.rotate(10*math.sin(t*3+i),resample=Image.BICUBIC)
        im.alpha_composite(p,(int(x-70),int(y)))
    return im.convert("RGB")
# audio
SR=44100; au=np.zeros(SR*D)
def add(t,sig):
    i=int(t*SR); n=min(len(sig),len(au)-i); au[i:i+n]+=sig[:n]
def note(f,dur,vol,dec):
    x=np.arange(int(dur*SR))/SR
    return vol*np.sin(2*np.pi*f*x)*np.exp(-x*dec)*np.minimum(1,x*200)
rng=np.random.default_rng(7)
def knock(f,vol):  # tahta tas sesi
    x=np.arange(int(0.12*SR))/SR
    click=rng.standard_normal(len(x))*np.exp(-x*220)*0.35
    body=np.sin(2*np.pi*f*x)*np.exp(-x*45)+0.5*np.sin(2*np.pi*f*2.7*x)*np.exp(-x*70)
    return vol*(body+click)
def whoosh(d,vol):
    x=np.arange(int(d*SR))/SR
    noise=np.convolve(rng.standard_normal(len(x)),np.ones(40)/40,mode="same")
    return vol*noise*np.sin(np.pi*x/d)**2
for i in range(8): add(0.15+i*0.09,knock(300+rng.integers(0,120),0.18))  # taslar diziliyor
for k in range(1,15): add(k,knock(900 if k<10 else 1300,0.07 if k<10 else 0.18))  # geri sayim
tmp=b.copy()
for n,(st,*_) in enumerate(MV):
    m=sol[n]; cap=tmp.is_capture(m); tmp.push(m); t=st+DUR
    add(st,knock(500,0.2)); add(st,whoosh(DUR,0.9))
    add(t,knock(190,0.7))
    if cap: add(t+0.07,knock(420,0.55))
    if tmp.is_checkmate():
        for j,f in enumerate([784,1047,1319]): add(t+0.25+j*0.12,note(f,0.8,0.18,5))
    elif tmp.is_check(): add(t+0.2,note(988,0.5,0.25,8))
au=np.clip(au,-1,1)
with wave.open("a.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((au*32767).astype(np.int16).tobytes())
p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","a.wav","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-shortest","short.mp4"],stdin=subprocess.PIPE)
still=None
for i in range(FPS*D):
    p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close(); print(p.wait())
open("id.txt","w").write(PID)
