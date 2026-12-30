import json
import math
from pathlib import Path
from shapely.geometry import Polygon, box as B
from shapely.ops import unary_union

I_,V_,F_='ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ','ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ',['']+list('ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ')
LIE,MIX='ㅗㅛㅜㅠㅡ','ㅘㅙㅚㅝㅞㅟㅢ'; TOP,FOOT=74,962
S={}
U=lambda L:unary_union([q for q in L if q is not None and not q.is_empty])
R=lambda a,b,c,d:B(min(a,c),min(b,d),max(a,c),max(b,d))
PL=json.loads((Path(__file__).parent / 'place.json').read_text(encoding='utf-8')); CL={v:g for g in ('ㅏㅑ','ㅓㅕ','ㅣ','ㅐㅒ','ㅔㅖ','ㅗㅛ','ㅜㅠ','ㅡ','ㅘㅙㅚ','ㅝㅞㅟ','ㅢ') for v in g}; KIND={v:'L' if v in LIE else 'M' if v in MIX else 'S' for v in V_}
def place(I,V,F):
    o={}
    for q,(mu,x) in PL.items():
        if (q[-1]=='1')==bool(F): o[q[:-1]]=mu+sum(x.get(k,0) for k in ('v'+V,'i'+I+KIND[V],'I'+I+CL[V],'f'+F+KIND[V],'F'+F+CL[V]))
    return o

def ell(a,b,c,d,n):
    mx,my,rx,ry=(a+c)/2,(b+d)/2,(c-a)/2,(d-b)/2; P=[]
    for i in range(96): t=2*math.pi*i/96; s,k=math.sin(t),math.cos(t); P.append((mx+rx*math.copysign(abs(k)**(2/n),k),my+ry*math.copysign(abs(s)**(2/n),s)))
    return Polygon(P)

LINE={**{f:0 for f in 'ㄱㅁㅂㅋㄲㄺㄻㄼ'},'ㄴ':32,'ㄷ':20,'ㄹ':12,'ㅌ':22,'ㅍ':20,'ㅇ':5,'ㅅ':48,'ㅆ':82,'ㅈ':46,'ㅊ':46,'ㅎ':24,'ㅄ':86,'ㄳ':82,'ㄵ':50,'ㄶ':34,'ㄽ':80,'ㄾ':20,'ㄿ':20,'ㅀ':30}

OPEN='ㅅㅆㅈㅉㅊ'
class Pen:
    def __init__(s,k): s.v,s.h=S['V']*k,S['H']*k
    def bar(s,a,c,y,k=1): return R(a,y,c,y+s.h*k)
    def up(s,x,b,d): return R(x,b,x+s.v,d)
    def corner(s,x,y,sx,sy,k=1,cap=9e9):
        r=min(S['TURN'],cap); v,h=s.v,s.h*k; r=max(r,0); o=ell(x if sx>0 else x-2*r,y if sy>0 else y-2*r,x+2*r if sx>0 else x,y+2*r if sy>0 else y,2.2) if r>1 else None
        if not o: return lambda g:g
        q=R(x,y,x+sx*r,y+sy*r); ri,rj=max(r-v*.86,14),max(r-h*.86,14); cx,cy=x+sx*(v+ri),y+sy*(h+rj); inn=R(x+sx*v,y+sy*h,cx,cy).difference(ell(cx-ri,cy-rj,cx+ri,cy+rj,2.2)); return lambda g:U([g.difference(q.difference(o)),inn])
    def giyeok(s,a,b,c,d,k=1): return s.corner(c,b,-1,1,k,(d-b)*.6)(U([s.bar(a,c,b,k),s.up(c-s.v,b,d)]))
    def rieul(s,a,b,c,d,k=.94,out=12):
        m=(b+d-s.h*k)/2; r=c-(out if c-a>300 else 4); cap=(m-b+s.h*k)*.62; g=U([s.bar(a,r,b,k),s.up(r-s.v,b,m+s.h*k),s.bar(a,r,m,k),s.up(a,m,d),s.bar(a,c,d-s.h*k,k)]); return s.corner(a,d,1,-1,k,cap)(s.corner(r,b,-1,1,k,cap)(g))

    def cons(s,j,a,b,c,d,at):
        v,h=s.v,s.h; W,H=c-a,d-b; m=(a+c)/2; low=at=='final'; cap=H*.4
        if j=='ㅇ': return s.ring(a,b,c,d)
        if j=='ㅅ': return s.legs(a,b,c,d)
        if j=='ㅆ': return s.double(a,b,c,d)
        i=min(32,W*.055)
        if j=='ㅉ': return U([s.bar(a+i*.6,c-i*.6,b),s.double(a,b+h*.5,c,d)])
        if j in 'ㄱㅋㄲ':
            if at=='side':
                if j=='ㄲ': q=a+W*.47; left=s.swing(q-v*.30,a,b+h*.5,d,v*.97); return U([s.bar(a+12,c,b),left,s.swing(c-v/2,q,b+h*.5,d,v).difference(left.buffer(max(12,sl_()*.75),join_style=2)),R(c-v,b,c,b+h*.55)])
                g=U([s.bar(a+14,c,b),s.swing(c-v/2,a,b+h*.5,d,v),R(c-v,b,c,b+h*.55)]); return g if j=='ㄱ' else U([g,s.bar(a+20,c-v*.7,b+H*.42-h*.2,.95)])
            g=s.giyeok(a,b,c,d)
            if j=='ㄲ': x=a+W*(.37 if low else .21 if at=='mix' else .13 if at=='pair' else .28); g=U([g,R(x,b,x+v,d)])
            return g if j!='ㅋ' else U([g,s.bar(a,c-v*.5,b+H*.46-h*.2,.95)])
        if j=='ㄴ': return s.corner(a,d,1,-1,1,cap*1.2)(U([s.up(a,b,d),s.bar(a,c,d-h)]))
        if j=='ㄷ': return s.corner(a,d,1,-1,1,cap)(U([s.bar(a,c-(22 if W>300 else 8),b),s.up(a,b,d),s.bar(a,c,d-h)]))
        if j=='ㅌ': k=.94; return s.corner(a,d,1,-1,k,cap)(U([s.bar(a,c-20,b,k),s.bar(a,c-32,(b+d-h*k)/2,k),s.up(a,b,d),s.bar(a,c,d-h*k,k)]))
        if j=='ㅁ': return s.corner(a,d,1,-1,1,cap)(R(a,b,c,d).difference(R(a+v,b+h,c-v,d-h)))
        if j=='ㅍ': x,y=a+W*.30,c-W*.30; return U([s.bar(a+6,c-6,b),R(x-v/2,b,x+v/2,d),R(y-v/2,b,y+v/2,d),s.bar(a-2,c+2,d-h)])
        k=.93; hh=h*k; n=a+W*.40; c2=a+W*.71; ys=b+H*.36
        if j in 'ㄺㄾㄿ':
            q=a+W*(.50 if j=='ㄺ' else .43); e=(b+d-hh)/2; run=j in 'ㄾㄿ'; g=U([s.bar(a,q,b,k),s.up(q-v,b,e+hh),s.bar(a,q,e,k),s.up(a,e,d),s.bar(a,c if run else q+14,d-hh,k)]); g=s.corner(a,d,1,-1,k,H*.28)(g); g=s.corner(q,b,-1,1,k,H*.28)(g) if j!='ㄺ' else g
            if j=='ㄺ': return U([g,s.giyeok(a+v,b,c,d,k)])
            return U([g,{'ㄾ':lambda:U([s.up(q+44,b,d),s.bar(q+44,c-14,b,k),s.bar(q+44,c-22,e,k)]),'ㄿ':lambda:U([s.bar(q+40,c,b,k),R(q+40+(c-q-40)*.27-v/2,b,q+40+(c-q-40)*.27+v/2,d),R(c-(c-q-40)*.27-v/2,b,c-(c-q-40)*.27+v/2,d)])}[j]()])
        raise SystemExit(j)

ROW={'ㄱ':(1.7,.6),'ㄲ':(1.7,.6),'ㅋ':(2.5,1),'ㄴ':(2,.9),'ㄷ':(2,1),'ㄸ':(2,1),'ㄹ':(3,2),'ㅁ':(2,1),'ㅂ':(2.4,1),'ㅃ':(2.4,1),'ㅅ':(2,1.3),'ㅆ':(2.1,1.3),'ㅇ':(2,1.75),'ㅈ':(2.7,1.2),'ㅉ':(2.8,1.3),'ㅊ':(3.0,1.5),'ㅌ':(3,2),'ㅍ':(2,1.3),'ㅎ':(3.6,2.2),'ㄳ':(2.1,.6),'ㄵ':(2.7,.5),'ㄶ':(3.4,2.2),'ㄺ':(3,2),'ㄻ':(3,2),'ㄼ':(3,2),'ㄽ':(3,2),'ㄾ':(3,2),'ㄿ':(3,2),'ㅀ':(3.4,2.2),'ㅄ':(2.4,1)}
COL={'ㄱ':1.7,'ㄲ':2.9,'ㅋ':1.7,'ㄴ':1.5,'ㄷ':1.5,'ㄸ':3.2,'ㄹ':1.9,'ㅁ':2,'ㅂ':2,'ㅃ':3,'ㅅ':2.3,'ㅆ':3.9,'ㅇ':2,'ㅈ':2.3,'ㅉ':3.9,'ㅊ':2.3,'ㅌ':1.6,'ㅍ':2.6,'ㅎ':2,'ㄳ':3.6,'ㄵ':3.5,'ㄶ':3.6,'ㄺ':3.1,'ㄻ':4.2,'ㄼ':4.4,'ㄽ':3.9,'ㄾ':3.7,'ㄿ':4.3,'ㅀ':4,'ㅄ':4.5}
sl_=lambda: S['P']['SLIT']
w_=lambda: S['P']['SLIT']
def spike(m,v,y0,y1,up=True): return R(m-v/2,y0,m+v/2,y1)
def hat(m,v,b,h): return R(m-v/2,b,m+v/2,b+h*(S['HAT']+.4))
def edge(g,y,t,m=3): q=g.intersection(R(-99,y-t/2-m,3000,y+t/2+m)); return q.bounds[2] if not q.is_empty else -99
def sweep(x0,y0,x1,y1,v,h,sag=.74,flat=.60,rise=.20):
    W,H=x1-x0,y1-y0; a,b,c,d=(x0,y0),(x0,y0+H*sag),(x1-W*flat,y1-abs(W)*flat*rise),(x1+W*.06,y1+abs(W)*.06*rise); L,Q=[],[]
    for i in range(41):
        t=i/40; u=1-t; p=[u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] for k in (0,1)]; q=[3*u*u*(b[k]-a[k])+6*u*t*(c[k]-b[k])+3*t*t*(d[k]-c[k]) for k in (0,1)]; n=math.hypot(*q) or 1; w=(h+(v-h)*abs(q[1]/n))/2
        L.append((p[0]-q[1]/n*w,p[1]+q[0]/n*w)); Q.append((p[0]+q[1]/n*w,p[1]-q[0]/n*w))
    return Polygon(L+Q[::-1]).buffer(0).intersection(R(min(x0-v,x1),y0,max(x0+v,x1),y1+H))
CORNER=208; FLATTEN=1.27
def quarter(a,b,c,d,rx,ry,n=2.3):
    P=[]
    for i in range(128): t=2*math.pi*i/128; x,y=math.cos(t),math.sin(t); P.append(((c-rx if x>0 else a+rx)+rx*math.copysign(abs(x)**(2/n),x),(d-ry if y>0 else b+ry)+ry*math.copysign(abs(y)**(2/n),y)))
    return Polygon(P).buffer(0)
def radii(a,b,c,d):
    W,H=c-a,d-b; q=W/H
    if q<.95: ry=min(H/2,S['P'].get('RING',CORNER)*(1+.22*max(0,q-.55)/.4)); return min(W/2,ry*FLATTEN),ry
    return min(W/2,H/2*(1.04+.06*min(1,max(0,q-1)/.8))),H/2
def oval(a,b,c,d): return quarter(a,b,c,d,*radii(a,b,c,d))
def rim(b,t,deep,side):
    q=oval(*b).intersection(R(-999,t-.5,3000,t+.5) if side=='x' else R(t-.5,-999,t+.5,3000)); z=q.bounds if not q.is_empty else ((b[0]+b[2])/2,)*4 if side=='x' else ((b[1]+b[3])/2,)*4; return (z[2] if side=='x' else z[3])-deep
class Heavy(Pen):
    def ring(s,a,b,c,d): v=min(s.v,(c-a)*.325); h=min(s.h,(d-b)*.35); rx,ry=radii(a,b,c,d); return oval(a,b,c,d).difference(quarter(a+v,b+h,c-v,d-h,min(max(rx-v,min(ry-h,(d-b)/2-h)*(1.6 if .95<(c-a)/(d-b)<1.7 else 1.02),16),(c-a)/2-v),min(max(ry-h,14),(d-b)/2-h)))
    def __init__(s,h,v,w): s.h,s.v,s.w=h,v,w; s.k0=.30; s.hang=False
    def hring(s,a,b,c,d,at): m=(a+c)/2; t=s.h*S['HAT']; y=b+t+(s.h+min(s.w,S['P']['AIR']) if at!='final' and not s.hang else s.h*.12); r=(c-a)*((.955 if s.h>85 else .88) if at in('mix','side') else .93) if d-b<640 or at in('lie','final','half','mix') else min((c-a)*.96,max((d-y)*1.5,2*s.v+s.w)); return m-r/2,y,m+r/2,d
    def cons(s,j,a,b,c,d,at):
        v,h,w=s.v,s.h,s.w; m=(a+c)/2; W,H=c-a,d-b; cap=min(H*.34,h*1.3)
        if j=='ㅎ': return U([hat(m,v,b,h),s.bar(a,c,b+h*S['HAT']),s.ring(*s.hring(a,b,c,d,at)).difference(R(a-9,b-999,c+9,b+h*S['HAT']) if at=='final' or s.hang else R(0,0,1,1))])
        if j=='ㅊ': i=min(14,W*.02); t=h*S['HAT']; return U([hat(m,v,b,h),s.bar(a+i,c-i,b+t),s.legs(a,b+t+h*.5,c,d)])
        if j in 'ㅂㅃ': n=2 if j=='ㅂ' else 3; xs=[a+(W-v)*i/(n-1) for i in range(n)]; y=max(d-2*h-w,b+(H-2*h)*.50) if H<3.6*h else b+(H-2*h)*.46; return s.corner(a,d,1,-1,1,cap)(U([s.up(x,b,d) for x in xs]+[s.bar(a,c,y),s.bar(a,c,d-h)]))
        if j=='ㄲ' and at!='side': q=a+W*s.k0+v; return U([s.giyeok(a,b,q,d),s.giyeok(q+sl_()*(1.4 if s.h>85 else 1.1),b,c,d)])
        if j=='ㅄ': x=a+(W-sl_())*.50; return U([s.cons('ㅂ',a,b,x,d,at),s.grow(x+(c-x)*.54,b,b+H*.34,x+sl_()*.62,d),s.pairleg(x+(c-x)*.54,b,b+H*.34,c,d)])
        if j=='ㄼ': x=a+W*.50; z=x+sl_(); g=s.rieul(a,b,x,d,1); return U([g,s.cons('ㅂ',z,b,c,d,'half'),s.bar(a,c,d-h)])
        if j=='ㄻ': x=a+W*.50; z=x+sl_(); g=s.rieul(a,b,x,d,1); return U([g,R(z,b,c,d).difference(R(z+v,b+h,c-v,d-h)),s.bar(a,c,d-h)])
        if j in 'ㄳㄽ': x=a+W*(.47 if j=='ㄳ' else .49); g=s.giyeok(a,b,x,d) if j=='ㄳ' else s.rieul(a,b,x,d,1); k=x+(c-x)*.52; return U([g,s.grow(k,b,b+H*.34,x+sl_()*.62,d),s.pairleg(k,b,b+H*.34,c,d)])
        if j in 'ㄶㅀ': x=a+W*(.40 if j=='ㄶ' else .47); z=x+sl_(); g=s.corner(a,d,1,-1,1,cap)(U([s.up(a,b,d),s.bar(a,x,d-h)])) if j=='ㄶ' else s.rieul(a,b,x,d,1); return U([g,s.cons('ㅎ',z,b,c,d,'final')])
        if j=='ㄸ': x=a+(W-v)*.5; return s.corner(a,d,1,-1,1,cap)(U([s.bar(a,c,b),s.up(a,b,d),s.up(x,b,d),s.bar(a,c,d-h)]))
        if j=='ㄵ': n=a+(W-w_())*.40; z=n+w_(); k=z+(c-z)*.47; i=min(20,W*.03); return U([s.corner(a,d,1,-1,1,cap)(U([s.up(a,b,d),s.bar(a,n,d-h)])),s.bar(z+i,c-i,b),s.grow(k,b+h*.5,b+H*.34,z,d),s.pairleg(k,b+h*.5,b+H*.34,c,d)])
        if j in 'ㄱㅋ' and at=='side':
            k=min(1,(H-sl_()*2)/h/2.9) if j=='ㅋ' else 1; g=U([s.bar(a,c,b,k),s.swing(c-v/2,a,b+h*k*.5,d,v)])
            if j=='ㄱ': return g
            y=b+k*h+max(sl_()*.95,(H-k*h)*.42-k*h*1.2); return U([g,s.bar(a+12,min(c,edge(g.intersection(R(a+W*.4,y,3000,y+k*h)),y+k*h/2,h*.5))-v*.5,y,k)])
        if j=='ㅈ': return U([s.bar(a+4,c-4,b),s.legs(a,b+h*.5,c,d)])
        if j=='ㄹ': return s.rieul(a,b,c,d,out=0)
        if j=='ㅋ': g=Pen.cons(s,'ㄱ',a,b,c,d,at); y=b+h+w; return U([g,s.bar(a+(20 if at=='side' else 0),min(c,edge(g.intersection(R(0,b+h*1.2,3000,3000)),y+h/2,h*.2))-v*.5,y,1)])
        return Pen.cons(s,j,a,b,c,d,at)
    def legs(s,a,b,c,d):
        m=(a+c)/2; W,H=c-a,d-b; q=min(s.v,W*(.27+.07*max(0,min(1,(s.v-142)/54)))); k=min(s.h*1.03,H*.42); dx=W/2; y1=d-k*.5-W*.012*(H>W*.5); z=max(0,min(1,(H/W-.86)/.5)); y=max(b,y1-(1.16+.31*z)*dx); f=max(0,min(1,(.78-H/W)/.30)); y=max(y,b+H*.10*f); sag,flat,rise=(.52+.10*z+.06*f,.60-.08*z+.05*f,(.01+.07*max(0,min(1,(H/W-.4)/.4))+.21*z)*(1-f))
        return R(a,b,c,d).intersection(U([R(m-q/2,b,m+q/2,y+1)]+[sweep(m,y,x,y1,q,k*.94,sag,flat,rise) for x in (a,c)]))
    def double(s,a,b,c,d):
        W=c-a; H=d-b; q=min(s.v,W*.17); k=min(s.h,H*.5); L,Q,m=a+W*.27,c-W*.27,(a+c)/2; r=.20 if H>W*.35 else .10; f=lambda x,X,y,w:sweep(x,b,X,y,w,k*.94,rise=r); return R(a,b,c,d).intersection(U([f(L,a,d-k*.55,q),f(Q,c,d-k*.55,q),f(L,m+q*.2,d-k*.55-H*.10,q).intersection(R(0,0,m,2000)),f(Q,m-q*.2,d-k*.55-H*.10,q).intersection(R(m,0,3000,2000))]))
    def grow(s,c,top,ys,X,y1): w=min(s.v*.86,abs(c-X)*.85); k=min(s.h,(y1-top)*.5); return sweep(c,top,X-(c-X)*.10,y1-k*.55,w,k*.92,rise=.18).intersection(R(X,0,3000,y1))
    def pairleg(s,c,top,ys,X,y1): w=min(s.v*.86,abs(c-X)*.85); k=min(s.h,(y1-top)*.5); return sweep(c,top,X,y1-k*.55,w,k*.92,rise=.18).intersection(R(-99,0,X,y1))
    def swing(s,X,x0,y0,y1,w):
        X+=w/2; e=min(s.h*1.02,(y1-y0)*.55); rx=X-x0; ry=min(y1-y0-s.h*.62,rx*(1+.9*max(0,min(1,(.50-rx/(y1-y0))/.18)))); ys=y1-ry; q=lambda a,b: [(x0+a*math.cos(math.pi/2*i/40),ys+b*math.sin(math.pi/2*i/40)) for i in range(41)]
        return Polygon([(X-w,y0),(X,y0)]+q(rx,ry)+q(max(rx-w,20),max(ry-e,12))[::-1]).buffer(0)
FREE='ㅅㅆㅈㅉㅊㄴㄷㄸㅌㄹㅍㄱㄲㅋ'
FULL='ㄹㄺㄻㄼㄽㄾㄿㅀㅌ'
SPLIT=.556; TOPS={'ㅋ':.05,'ㅎ':.04,'ㄹ':.033,'ㅌ':.033,'ㄲ':.015,'ㅊ':.012,'ㅃ':.012}; LOWS={'ㄴ':.055,'ㄱ':.026,'ㅅ':.02,'ㅎ':-.045,'ㄶ':-.055,'ㅊ':-.045,'ㅌ':-.07,'ㄾ':-.045,'ㄵ':-.03,'ㅄ':-.035,'ㄷ':-.006,'ㅂ':-.015,'ㅈ':-.015,'ㅋ':-.006,'ㅍ':-.006,**{f:-.066 for f in 'ㄹㄺㄻㄼㄽㄿㅀ'}}
def share(parts,top,foot,P,full=1):
    U_=sum(p[0] for p in parts); N=sum(p[1] for p in parts); A=foot-top; h=min(P['H']*full,(A-N*P['SLIT'])/U_); return h,(A-U_*h)/max(N,.01)
def syllable(ch,bare=False):
    P=S['P']; k=P['WID']; T=920*k; n=ord(ch)-0xac00; I,V,F=I_[n//588],V_[n%588//28],F_[n%28]; q=place(I,V,F); out=[]; L0,R0=P['EDGE'],T-P['EDGE']; sl=P['SLIT']; g=P['GAP']; hat=I in 'ㅎㅊ'; top=36 if hat else 66
    core='ㅗ' if V in 'ㅗㅛㅘㅙㅚ' else 'ㅜ' if V in 'ㅜㅠㅝㅞㅟ' else 'ㅡ' if V in 'ㅡㅢ' else ''; rI,rF=ROW[I],(ROW[F][0],ROW[F][1]*(1 if F=='ㄴ' else 1.9 if F in 'ㄱㄲ' else 1.5 if F in 'ㅁㅂ' else (.80 if I=='ㅇ' else 1.0) if F=='ㅇ' else (.55 if F=='ㅎ' else .5) if F in 'ㅎㄶㅀ' else .95 if F in 'ㄹㅌㄺㄻㄼㄽㄾㄿ' else 1)) if F else None;  joined=I in 'ㄱㄲㅋ' and bool(core)
    if joined: rI=(1 if I!='ㅋ' else 2,(3.0 if core=='ㅗ' else 2.5 if F else 1.8) if I!='ㅋ' else 3.0 if F or core=='ㅗ' else 2.1)
    hang=I=='ㅎ' and bool(core) and bool(F) and F in FULL
    if hang: rI=(2.75,1.0)
    if not core and I in 'ㄱㅋㄲ': rI=(2.25,1.25) if I!='ㅋ' else (3.1,2)
    lie_=V in LIE; seq=[('I',)+rI]
    if core: seq+=[('stub',.35,.5 if F else .75) if core=='ㅗ' and not joined else ('gap',0,0 if joined else 1),('bar',1,0)]
    low=V=='ㅝ' and joined and F and F not in FULL and F!='ㄴ'
    if F: seq+=[('gap2',1,1.7) if low else ('gap2',.35,.5) if core=='ㅜ' else ('gap2',0,1),('F',)+rF]
    elif core=='ㅜ': seq+=[('tail',1.3,.8 if P['H']>85 else 1.35 if V in MIX else 1.1)]
    FOOT=962; foot=962 if F or core=='ㅜ' else 884+P['FOOT'] if core and V in LIE else (824 if P['H']>85 else 784) if core else 876+P['FOOT']*(I in OPEN+'ㄱㅋㄲ'); y=top; full=1.06 if lie_ and not F else 1; h,w=share([s[1:] for s in seq],y,foot,P,full); gs=[s for s in seq if s[0] in ('gap','gap2') and s[2]==1]; fix=P['BETWEEN']*(1 if F else 2.6 if core=='ㅡ' and lie_ else 1.5 if core=='ㅜ' and lie_ else 1)
    if gs and w>fix: h,w=share([s[1:] for s in seq if s not in gs],y+fix*len(gs),foot,P,full)
    else: fix=w
    w=max(w,8); fix=max(fix,8); pos={}; cut=F and not core
    for s in seq: e=s[1]*h+s[2]*w if s not in gs else fix; pos[s[0]]=(y,y+e); y+=e
    if not core and not F: pos['I']=(pos['I'][0],foot)
    if cut:
        mid=66+896*(SPLIT+TOPS.get(I,0)+LOWS.get(F,0)); fix=P['BETWEEN']*(1 if P['H']>85 else .8); pos=dict(I=(top,mid-fix/2),F=(mid+fix/2,FOOT)); parts=[(mid-fix/2-top,*rI),(FOOT-mid-fix/2,*ROW[F])]
        h=min([P['H']]+[A/(b_+n_*sl/P['H']) for A,b_,n_ in parts]); w=max(8,min((A-b_*h)/max(n_,.5) for A,b_,n_ in parts))
    mix=V in MIX; lie=V in LIE; two=V in 'ㅐㅒㅔㅖㅙㅞ'
    if lie: i_=0; b=[L0+i_,pos['I'][0],R0-i_,pos['I'][1]]; v0=P['V']; stem=None
    else:
        arm=P['ARM'] if V in 'ㅏㅑㅘ' else 0; free=I in FREE; thin=max(0,140-P['V'])*1.25; wide_=COL[I]>2.4
        gap=((122 if V in 'ㅚㅟㅢ' else 84)+thin*.6 if core else {'ㅣ':196,'ㅏ':168,'ㅑ':168,'ㅓ':204,'ㅕ':204,'ㅐ':88,'ㅒ':88,'ㅔ':124,'ㅖ':124}[V]+thin)*(.62 if wide_ else 1.24 if I in 'ㄱㅋ' and V in 'ㅏㅑㅣㅓㅕ' else .46 if I=='ㅎ' and F and V in 'ㅏㅑㅣ' else .74 if I=='ㅎ' and V in 'ㅏㅑㅣㅓㅕ' else (.86 if I in OPEN else .72) if F and V in 'ㅏㅑ' else (.94 if I in OPEN else .80) if F and V=='ㅣ' else 1)*(P['ROOM'] if not core else 1); tw={'ㅐ':98,'ㅒ':98,'ㅙ':90}.get(V,70)+thin*1.05; right=P['EDGE'] if not two else P['EDGE']-8
        sr=T-right if not arm else T-36-arm; left=34 if I in OPEN and not F and not core else P['EDGE']-(26 if F and I in 'ㅇㅎㅅㅆ' else 6)
        gap+=S['FLAG']*(.7 if two else .35)*(not core)
        v0=min(P['V'],(sr-left-gap-(tw if two else 0)-(COL[I]-1)*sl*P['HOLE'])/(COL[I]+1+two)); a=sr-v0-(tw+v0 if two else 0); b=[left,pos['I'][0],a-gap,pos['I'][1]]; short=gap*(1.04 if I not in 'ㄱㄲㅋㄹ' else .80) if V in 'ㅓㅕㅔㅖㅝㅞ' else 0
    if V=='ㅝ' and joined and F and F in FULL: b[2]=min(b[2],a-short*.62-sl*1.1)
    if V=='ㅝ' and not F: b[2]=max(b[2],a-(g+58 if I=='ㅇ' else g+30 if not joined else g+20))
    pI=Heavy(h,min(v0,((b[2]-b[0])-sl*(COL[I]-1)*max(.9,P['HOLE']))/COL[I]),w);
    if I=='ㄲ' and core=='ㅗ': k0=.13 if V=='ㅛ' else .25 if lie else .21; pI.k0=k0; m_=(3,1.6) if V!='ㅛ' else (4,2.6); pI.v=min(pI.v,((b[2]-b[0])*(1-k0)-m_[1]*sl)/m_[0])
    pI.hang=hang; vI=pI.v; run=not lie and F in ('ㄴ','ㅂ','ㅁ'); bot=FOOT if not F else pos['bar'][1] if core in ('ㅗ','ㅡ') and mix else pos['F'][0]-sl
    if I=='ㅇ' and not F and not lie: m=(b[1]+b[3])/2; ww=min(b[2]-b[0],b[3]-b[1]+80*k if not mix else (b[3]-b[1])*1.44); b=[b[2]-ww-(b[2]-b[0]-ww)/2,b[1],b[2]-(b[2]-b[0]-ww)/2,b[3]]
    if I=='ㅇ' and mix and not F and b[3]-b[1]>(b[2]-b[0])*.76: b[3]=b[1]+(b[2]-b[0])*.76
    if I=='ㅇ' and F and not lie and not core and b[2]-b[0]>(b[3]-b[1])*1.22: e=((b[2]-b[0])-(b[3]-b[1])*1.22)*.18; b[0]+=e*.30; b[2]-=e*.70
    bars=lambda ys,x,X,t: [R(x,y-t/2,X,y+t/2) for y in ys]
    if core:
        y0,y1=pos['bar']; X=a+4 if mix and V not in 'ㅝㅞㅟ' else b[2] if V=='ㅝ' and joined else a-(g+42) if V=='ㅝ' and not F else (b[2] if joined and V=='ㅟ' else a-(g*.7 if V!='ㅟ' else 100+thin*.6) if mix else R0); out.append(R(L0,y0,X,y1)); m=(b[0]+b[2])/2; vS=min(v0,P['V']*.9)
        if core=='ㅗ':
            if V=='ㅛ': vS=min(vS,(T*.5)/3); xs=[m-T*.196,m+T*.196] if not joined else [b[0]+(b[2]-b[0]-vI)*.27,b[0]+(b[2]-b[0]-vI)*.70]
            else: xs=[m if not joined else b[0]+(b[2]-b[0]-vI)*(.48 if I!='ㄲ' else .60)]
            if I=='ㄲ': k0=pI.k0; p0,p1=b[0]+(b[2]-b[0])*k0+vI,b[2]-vI; e=len(xs); vS=min(vS,(p1-p0-(e+1)*sl*.8)/e); xs=[p0+(p1-p0)*(i+.5)/e for i in range(e)]
            under=pI.cons(I,*b,'mix' if mix else 'lie') if V=='ㅛ' and I in 'ㅅㅈㅊ' else None
            for x in xs: t=(min(rim(b,x-vS/2,h*.5,'y'),rim(b,x+vS/2,h*.5,'y')) if I=='ㅇ' else b[3]-h*.5 if I in 'ㅎㅁㄴㄷㄹㅂㅌㅍㄸㅃ' else b[3]-h*1.0 if I in 'ㅆㅉ' and V!='ㅛ' else min(max(b[3],under.intersection(R(x-vS/2-sl*.3,0,x+vS/2+sl*.3,2000)).bounds[3]+sl*.8),y0-h*.12)+(12 if not F else 0) if under is not None else b[3]+(12 if not F else 0) if V=='ㅛ' and I in OPEN else y0-(y0-b[3])*.5-h*.3) if not joined else y0-(w*1.45 if I!='ㅋ' else w*.75); vv=min(vS,(b[2]-b[0]-vI)*.42/(len(xs)**.6)) if joined and I!='ㄲ' else vS; out.append(spike(x,vv,t,y1) if I in OPEN or joined else R(x-vv/2,t,x+vv/2,y1))
        if core=='ㅜ':
            vS=vS if V!='ㅠ' else min(vS,T*.24); xs=[m-T*.202,m+T*.202] if V=='ㅠ' else [m+(vS*.18 if mix and F in tuple('ㄴㄵㄶ') else 0)]; e=(pos['tail'][1] if not F else pos['F'][0]+(-sl*.75 if F in 'ㄳㄺㄻㄼㄽㄾㄿㅀㄲㄵㄶㅆㅄ' or F=='ㅅ' and mix or F=='ㄴ' and two else h*.4 if F not in 'ㄴㄵㄶㅅㅆㅎㅊㅄㅂ' else h*(S['HAT']+.3) if F in 'ㅎㅊ' and V!='ㅠ' else -sl*.8 if F in 'ㅎㅊ' else 0))
            if F in tuple('ㄴㅂ'): room=L0+mix*T*.03+min(P['V'],(b[2]-b[0])/COL[F])+sl*1.05+vS/2; off=max(0,room-xs[0]); xs=[xs[0]+off,xs[1]-off] if len(xs)>1 else [xs[0]+off]
            for x in xs: out.append(R(x-vS/2,y0,x+vS/2,e) if F else spike(x,vS,y0,e,False))
        if joined: b[3]=y1
        if mix and joined and core=='ㅗ': b[3]=y0-sl
    if not lie:
        out.append(R(a,66,a+v0,FOOT if run and not two else bot))
        if two: out.append(R(sr-v0,66,sr,FOOT if run else bot))
        ht=min(h*1.0,P['H']); span=bot-66; ys=[66+span*(.40 if V not in 'ㅓㅔ' or F else .37)] if V not in 'ㅑㅒㅕㅖ' else [66+span*.44-(ht*.93+sl)/2-6,66+span*.44+(ht*.93+sl)/2+6] if V in 'ㅑㅒ' else [66+span*((.29 if not F else .24))]*2; t=ht if len(ys)==1 else min(ht*.93,(span*.8-sl)/2); ys=[ys[0],max(66+span*(.58 if not F else .60),ys[0]+t+sl)] if V in 'ㅕㅖ' else ys
        if V in 'ㅏㅑㅘ': out+=[R(a,y-t/2,sr+arm,y+t/2) for y in ys]
        if V in 'ㅐㅒㅙ': out+=bars(ys,a,sr,t)
        if V in 'ㅓㅕㅔㅖㅝㅞ':
            under=core and V=='ㅝ' and (not F or joined and F not in FULL)
            if core: ys=[b[1]+(min(b[3],pos['bar'][0]-sl)-b[1])*(.5 if I not in OPEN+'ㄲ' else .40)]; t=min(t,b[3]-b[1])
            if under: lo=pos['bar'][1]+sl; hi=(FOOT-h*.55) if not F else bot if low else pos['F'][1]-h-sl; lo-=sl*.4*bool(low); t=min(t,hi-lo) if hi-lo>30 else 30; y=hi-t/2 if low else max(lo+t/2,(lo+hi)/2 if F else lo+t/2+(hi-lo-t)*.55); out.append(R(max(m+vS*.5+sl*1.4,a-215),y-t/2,a+4,y+t/2)); ys=[]
            hr=pI.hring(*b,'side') if I=='ㅎ' else None; mid_=(hr[1]+hr[3])/2 if hr else 0
            if hr and not core:
                t=min(t,(hr[3]-hr[1]-sl*.95)/2*.90) if len(ys)>1 else min(t,(hr[3]-hr[1])*.6); ys=[mid_-(t+sl*.95)/2,mid_+(t+sl*.95)/2] if len(ys)>1 else [mid_]
            ys=[max(mid_,b[1]+h*(S['HAT']+1)+sl*.7+t/2)] if hr and core else ys;
            if core and I=='ㅇ' and ys:
                gapr=sl*(1.0 if P['H']>85 else .8); least=short*.55+20; cut_=lambda: rim(b,ys[0],0,'x')+gapr
                while b[2]>b[0]+(b[3]-b[1])*1.05 and a-cut_()<least: b[2]-=4
                out.append(R(cut_(),ys[0]-t/2,a+4,ys[0]+t/2))
            elif not ys: pass
            elif free:
                at='side' if not core else 'mix'; least=short*.62; start=lambda: max([a-short]+[edge(pI.cons(I,*b,at),y,t,sl*.6)+sl*.9 for y in ys])
                while b[2]>b[0]+160 and a-start()<least: b[2]-=6
                s0=start(); out+=[R(s0,y-t/2,a+4,y+t/2) for y in ys]
            else:
                for y in ys:
                    s0=rim(b,y,vI*.5,'x') if I=='ㅇ' else rim(hr,min(max(y,hr[1]+h*.6),hr[3]-h*.6),vI*.5,'x') if hr else b[2]-vI*.5; out.append(R(min(s0,a-short),y-t/2,a+4,y+t/2))
    if not bare: out.append(pI.cons(I,*b,'pair' if I=='ㄲ' and V=='ㅛ' else 'side' if not core else 'mix' if mix else 'lie'))
    if S['FLAG'] and not lie and not bare:
        u=out[-1].intersection(R(-99,0,a,66+h*.86+sl*.7)); fl=min(S['FLAG'],a-(u.bounds[2] if not u.is_empty else 0)-sl*1.3); arm_=[g for g in out[:-1] if abs(g.bounds[2]-a-4)<2 and g.bounds[1]<66+h*.86+sl*1.2 and g.bounds[1]>70]
        if fl>S['FLAG']*.8 and not arm_ and I in 'ㅇㄴㅅㅆㅊㅎ': out.insert(-1,R(a-fl,66,a+4,66+h*.86))
    if F:
        x1=(sr if not lie else b[2])+(LINE[F]*k**.5 if F not in 'ㅅㅆㅈㅊㅎㄵㄶㄳㅄㅀㄽ' else 20); x1=sr if run else min(x1,R0); x0=L0+(0 if lie else T*.03); f=[x0,pos['F'][0],x1,pos['F'][1]]; pf=Heavy(h,min(P['V'],((x1-x0)-sl*(COL[F]-1)*.9)/COL[F]),w); pf.k0=.48-pf.v/(x1-x0); pf.v=min(pf.v,v0) if run and F in tuple('ㅂㅁ') else pf.v; z=pf.cons(F,*f,'final'); out.append(z)
        if core=='ㅜ' and F in 'ㄴㅂ': out=[g.difference(R(-99,g.bounds[3]-14,3000,3000)) if g is not z and y0-1<g.bounds[1] and g.distance(z)<12 else g for g in out]
    return U(out)
