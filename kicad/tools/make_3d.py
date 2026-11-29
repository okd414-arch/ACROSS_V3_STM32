# ACROSS_V3.pretty のフットプリント用に、簡易3Dモデル (VRML、単位mm) を生成する。
# 本体の寸法はフットプリントの F.Fab 枠から、高さはデータシート・説明文から。
# 実行: "C:\Program Files\KiCad\10.0\bin\python.exe" tools\make_3d.py
import pcbnew, os
HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.dirname(HERE)
PRETTY = os.path.join(PRJ, 'ACROSS_V3.pretty')
OUT = os.path.join(PRJ, 'ACROSS_V3.3dshapes')
INSET = 0.05  # F.Fab の線幅の半分

BLACK=(0.08,0.08,0.09); GREY=(0.35,0.35,0.37); SILVER=(0.75,0.75,0.78); GOLD=(0.85,0.7,0.25); TAN=(0.78,0.7,0.5); BALL=(0.8,0.8,0.8)

class W:
    def __init__(s): s.items=[]
    def box(s,x0,x1,y0,y1,z0,z1,col):
        # フットプリント座標 (y下向き) で受け、3Dは y上向きなので反転
        Y0,Y1=-y1,-y0
        v=[(x0,Y0,z0),(x1,Y0,z0),(x1,Y1,z0),(x0,Y1,z0),(x0,Y0,z1),(x1,Y0,z1),(x1,Y1,z1),(x0,Y1,z1)]
        f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        s.items.append((col,v,f))
    def sphere(s,x,y,z,r,col,n=8):
        import math
        v=[];f=[]
        rings=[(-1.0,0.0)]  # 簡易: 8角形の楕円体を2段で近似
        pts=[(0.0,-r),(r*0.87,-r*0.5),(r,0.0),(r*0.87,r*0.5),(0.0,r)]
        base=0
        for (rr,zz) in pts:
            for k in range(n):
                a=2*math.pi*k/n
                v.append((x+rr*math.cos(a),-y+rr*math.sin(a),z+zz))
        m=len(pts)
        for i in range(m-1):
            for k in range(n):
                a=i*n+k;b=i*n+(k+1)%n;c=(i+1)*n+(k+1)%n;d=(i+1)*n+k
                f.append((a,b,c,d))
        f.append(tuple(range(n))[::-1]); f.append(tuple((m-1)*n+k for k in range(n)))
        s.items.append((col,v,f))
    def save(s,path):
        with open(path,'w',newline='\n') as fh:
            fh.write('#VRML V2.0 utf8\n')
            for col,v,f in s.items:
                fh.write('Shape{appearance Appearance{material Material{diffuseColor %g %g %g specularColor 0.3 0.3 0.3 shininess 0.3}}\n geometry IndexedFaceSet{solid FALSE coord Coordinate{point[%s]}\n coordIndex[%s]}}\n'%(col+(', '.join('%.4f %.4f %.4f'%p for p in v),', '.join(' '.join(map(str,q))+' -1' for q in f)))) 

def load(name):
    return pcbnew.FootprintLoad(PRETTY,name)
def fab(f):
    xs=[];ys=[]
    for g in f.GraphicalItems():
        if g.GetLayer()==pcbnew.F_Fab:
            b=g.GetBoundingBox();xs+=[b.GetLeft()/1e6,b.GetRight()/1e6];ys+=[b.GetTop()/1e6,b.GetBottom()/1e6]
    return min(xs)+INSET,max(xs)-INSET,min(ys)+INSET,max(ys)-INSET

def bga(name,h_total=1.10,ball_d=0.45):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    z0=ball_d*0.6
    w.box(x0,x1,y0,y1,z0,h_total,BLACK)
    w.box(x0,x0+0.8,y0,y0+0.8,h_total,h_total+0.01,GREY)  # 目印
    for p in f.Pads(): 
        q=p.GetPosition();w.sphere(q.x/1e6,q.y/1e6,ball_d/2,ball_d/2,BALL)
    return w
def sip(name,h=10.16):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.3,0.3+h,BLACK)
    for p in f.Pads():
        q=p.GetPosition();x=q.x/1e6;y=q.y/1e6
        w.box(x-0.25,x+0.25,y-0.25,y+0.25,-3.0,0.3,SILVER)
    return w
def qfn(name,h=0.8):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.0,h,BLACK)
    w.box(x0+0.2,x0+0.7,y0+0.2,y0+0.7,h,h+0.01,GREY)
    return w
def ind(name,h=5.0):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.0,h,GREY)
    for p in f.Pads():
        q=p.GetPosition();x=q.x/1e6
        s=-1 if x<0 else 1
        xe=x1 if s>0 else x0
        w.box(min(xe,xe-s*1.0),max(xe,xe-s*1.0),y0,y1,0.0,1.2,SILVER)
    return w
def usba(name,h=6.0):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.3,0.3+h,SILVER)
    w.box(x0+1.0,x1-1.0,y1,y1+0.02,0.3+0.5,0.3+h-0.5,BLACK)  # 挿入口
    for p in f.Pads():
        q=p.GetPosition();x=q.x/1e6;y=q.y/1e6
        w.box(x-0.3,x+0.3,y-0.3,y+0.3,-2.5,0.3,SILVER)
    return w
def microsd(name,h=1.85):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.0,h,SILVER)
    w.box(x0+2.0,x1-2.0,y1-1.0,y1+0.02,0.3,h-0.2,BLACK)
    return w
def fpc(name,h=1.0):
    f=load(name);x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.0,h*0.6,TAN)
    w.box(x0,x1,y0,y0+(y1-y0)*0.45,h*0.6,h,GREY)  # フリップ部
    return w

JOBS=[
 ('Converter_DCDC_SIP4_11.6x6mm_P2.54mm',sip),
 ('Converter_DCDC_SIP4_19.65x7.05mm_P2.54mm_Pins1-2-4-6',sip),
 ('FBGA-96_8x13mm_Layout9x16_P0.8mm',bga),
 ('FBGA-96_8x14mm_Layout9x16_P0.8mm',bga),
 ('FPC_XDFC-0522-45P_0.5mm_BackFlip',fpc),
 ('L_PSPMAA0805_8.5x8.0mm',ind),
 ('USB_A_Samtec_USB-A-S-X-X-TH_Horizontal',usba),
 ('WFQFN-44-1EP_5x6mm_P0.4mm_EP3.6x4.6mm',qfn),
 ('microSD_TF-01A_Hroparts',microsd),
]
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for name,fn in JOBS:
        fn(name).save(os.path.join(OUT,name+'.wrl'))
        mod=os.path.join(PRETTY,name+'.kicad_mod')
        t=open(mod,encoding='utf8',newline='').read()
        if '(model ' not in t:
            nl='\r\n' if '\r\n' in t else '\n'
            blk=('\t(model "${KIPRJMOD}/ACROSS_V3.3dshapes/%s.wrl"'+nl+'\t\t(offset (xyz 0 0 0))'+nl+'\t\t(scale (xyz 0.3937 0.3937 0.3937))'+nl+'\t\t(rotate (xyz 0 0 0))'+nl+'\t)'+nl)%name
            i=t.rstrip().rfind(')')
            t=t[:i]+blk+t[i:]
            open(mod,'w',encoding='utf8',newline='').write(t)
        print('ok',name)

# --- KiCad標準のフットプリントなのに3Dモデルが標準に無いもの (J403、J404: HRO TYPE-C-31-M-12) ---
# 標準モデル Connector_USB.3dshapes/USB_C_Receptacle_HRO_TYPE-C-31-M-12.step は KiCad 10 に存在しない。
# 実行: python tools/make_3d.py typec
def typec(h=3.26):
    f=pcbnew.FootprintLoad(r'C:\Program Files\KiCad\10.0\share\kicad\footprints\Connector_USB.pretty','USB_C_Receptacle_HRO_TYPE-C-31-M-12')
    x0,x1,y0,y1=fab(f);w=W()
    w.box(x0,x1,y0,y1,0.0,h,SILVER)
    w.box(x0+1.2,x1-1.2,y1,y1+0.02,0.5,h-0.5,BLACK)  # 挿入口 (+y側)
    for p in f.Pads():
        if p.GetDrillSize().x>0:
            q=p.GetPosition();w.box(q.x/1e6-0.3,q.x/1e6+0.3,q.y/1e6-0.3,q.y/1e6+0.3,-1.6,0.0,SILVER)
    return w
if __name__=='__main__' and 'typec' in __import__('sys').argv:
    os.makedirs(OUT,exist_ok=True)
    typec().save(os.path.join(OUT,'USB_C_Receptacle_HRO_TYPE-C-31-M-12.wrl'));print('ok typec')
