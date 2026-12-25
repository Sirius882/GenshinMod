"""Build both GIMI palettes and dynamic / ordinary skirt weights from the supplied PMX.
Units inside support functions are PMX units, positions in buffers are game metres.
"""
import json, hashlib, runpy
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


WORK=Path(__file__).resolve().parents[1]
ROOT=WORK.parents[1]
MOD=WORK/'Mod'
TMP=ROOT/'temp/MavuikaLily'
TMP.mkdir(parents=True,exist_ok=True)
META=json.loads((WORK/'Textures.json').read_text(encoding='utf8'))
SCALE=.091
def source():
    path=ROOT/'Models/Lily/Lily.pmx'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==META['pmx_sha256']
    read=runpy.run_path(str(ROOT/'tools/MMD/mmd_tools-4.5.14/core/pmx/__init__.py'))['load']
    m=read(str(path))
    p=np.array([v.co for v in m.vertices])
    w=np.zeros((len(p),4)); i=np.zeros_like(w,dtype=int)
    for k,v in enumerate(m.vertices):
        a=v.weight
        i[k,:len(a.bones)]=a.bones
        if a.type==0:w[k,0]=1
        elif a.type==2:w[k]=a.weights
        elif a.type==1:w[k,:2]=[a.weights[0],1-a.weights[0]]
        else:raise ValueError('Unexpected SDEF')
    assert np.allclose(w.sum(1),1)
    return p,w,i,np.array(m.faces),np.repeat(np.arange(len(m.materials)),[a.vertex_count//3 for a in m.materials]),np.array([v.normal for v in m.vertices]),np.array([v.uv for v in m.vertices]),np.array([a.location for a in m.bones])
def norm(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-15)
def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def axis_rot(a,b):
    a,b=norm(a),norm(b)
    return Rotation.from_rotvec(norm(np.cross(a,b))*np.arccos(a@b)).as_matrix()
def involved(ids,lo,hi):
    return (((i[ids]>=lo)&(i[ids]<=hi))*w[ids]).sum(-1)
def components(g):
    v=np.unique(g)
    _,ix=np.unique(np.round(p[v],5),axis=0,return_inverse=True)
    tri=ix[np.searchsorted(v,g)]
    count,labels=connected_components(coo_matrix((np.ones(tri.size),(tri.ravel(),tri[:,[1,2,0]].ravel())),shape=(tri.max()+1,)*2),directed=False)
    return [v[labels[ix]==z] for z in range(count)]

def table(y,knots,groups,size=92):
    # Interpolate adjacent links only. No top-four switching at a chain boundary.
    x=np.interp(y,knots,range(len(groups)))
    return np.maximum(0,1-np.abs(x[:,None]-np.arange(len(groups)))) @ np.eye(size)[groups]
def mix(a,b,t):
    return a+(b-a)*np.asarray(t).reshape(-1,1)
def rigid(v,group):
    B[v]=0;B[v,group]=1
def torso(y):
    return table(y,[11.48,12.48,13.12,13.98],[23,32,90,91])
def panel(x,y,z):
    # Shared pattern for both sides of the skirt and its superimposed trim.
    # The two faces open independently, with gradual coupling at side seams.
    left=smooth(x,-1.72,1.72)
    # Side seams need a long transition (not a sharp front/back split).
    width=1.55+.6*abs(x)
    front=np.clip(.5+(.49-z)/(2*width),0,1)
    out=np.zeros((len(x),92))
    out[:,6:10]=np.column_stack([front*(1-left),front*left,(1-front)*(1-left),(1-front)*left])
    # Begin below the lumbar transition so the four-weight limit cannot
    # drop a left/right link on the same side seam.
    return mix(torso(y),out,smooth(y,11.48,10.23))
def to_game(x):
    return x*[SCALE,SCALE,-SCALE]+[0,.0022,.070]

def map_body():
    T=np.zeros((964,92))
    def link(a,b):T[a,b]=1
    for a,b in [(6,23),(31,32),(32,90),(33,91),(34,67),(35,44),(449,2),(454,0)]:link(a,b)
    arm_info=[]
    for side,base,leg,shoulder,arm,twist,fore,roll,hand,digit,thigh,lower,shin,foot,toe in [
        (1,36,27,69,40,38,86,18,87,70,36,88,68,85,89),
        (-1,71,23,46,39,37,63,17,64,47,35,65,45,62,66)]:
        link(slice(base,base+4),shoulder)
        link(base+4,arm)
        link(base+5,twist)
        for idx,r in enumerate([.19,.57,.9]):T[base+6+idx,[arm,twist]]=[1-r,r]
        link(base+9,fore);link(base+10,roll)
        for idx,r in enumerate([.2,.58,.92]):T[base+11+idx,[fore,roll]]=[1-r,r]
        link(base+14,hand)
        for finger in range(5):
            start=base+15+4*finger
            link(start,hand)
            for phalanx in range(3):
                link(start+phalanx+(finger>0),digit+finger*3+phalanx)
            if finger==0:T[start,hand]=0
        link(leg,thigh);link(leg+1,shin);link(leg+2,foot);link(leg+3,toe)
        aux=106 if side==1 else 109
        T[aux:aux+3,23]=.48;T[aux:aux+3,thigh]=.52
        link(slice(948,953) if side==1 else slice(953,958),shin)
        link(slice(515,531) if side==1 else slice(531,547),arm)
        if side<0:link(slice(117,121),hand)
        # Align whole segments by rigid rotation, never scale a limb to a donor's nearest vertex.
        s,e,r=to_game(j[[base+4,base+9,base+14]])
        shoulder_p=s+[side*.003,0,.011]
        elbow=np.array([side*.233,1.241,-.006])
        wrist=np.array([side*.380,1.031,-.005])
        U=axis_rot(e-s,elbow-shoulder_p);F=axis_rot(r-e,wrist-elbow)
        elbow_p=shoulder_p+U@(e-s); wrist_p=elbow_p+F@(r-e)
        tips=[base+t for t in [15,16,17,20,21,22,24,25,26,28,29,30,32,33,34]]
        piv=(to_game(j[tips])-e)@F.T+elbow_p
        # The PMX thumb controller starts near the wrist. Its actual skin fold
        # is farther down the palm, between the first two thumb controls.
        piv[0]=.25*piv[0]+.75*piv[1]
        anchors.setdefault('finger_pivots',{})[str(digit)]=piv.round(7).tolist()
        arm_info.append(dict(side=side,shoulder=shoulder_p.tolist(),elbow=elbow_p.tolist(),wrist=wrist_p.tolist(),
            upper_degrees=float(np.degrees(Rotation.from_matrix(U).magnitude())),lower_degrees=float(np.degrees(Rotation.from_matrix(F).magnitude()))))
        ids=np.where((p[:,0]*side>0)&np.isin(vm,[11,13,14,15,16,25,27,28]))[0]
        amt=involved(ids,base+4,base+34)+involved(ids,515,546)+involved(ids,547,770)+involved(ids,117,120)+involved(ids,962,962)
        # A few bodice vertices have <8% arm helper weights. They stay on the bodice.
        ids=ids[(amt>.5)|((vm[ids]==15)&(p[ids,1]>13.45)&(abs(p[ids,0])>.75))]
        a=(q[ids]-e)@norm(r-s)
        k=smooth(a,-.072,.072)
        # The same falloff drives the inner lining and the shell at the elbow.
        fade=smooth(abs(p[ids,0]),.80,1.76)
        fade[np.isin(vm[ids],[13,14,25,27,28])]=1
        mapped=mix((q[ids]-s)@U.T+shoulder_p,(q[ids]-e)@F.T+elbow_p,k)
        q[ids]=mix(q[ids],mapped,fade)
        normal[ids]=norm(mix(normal[ids],mix(normal[ids]@U.T,normal[ids]@F.T,k),fade))
        # Coherent sleeve rings span upper arm, elbow, and forearm only.
        v=ids[np.isin(vm[ids],[13,14])]
        x=(to_game(p[v])-e)@norm(r-s)
        # Add ease to the front of both nested layers at the upper-arm fold.
        q[v,2]+=.006*smooth(q[v,2],.003,.021)*smooth(x,-.16,-.102)*smooth(x,.06,-.015)
        B[v]=table(x,[-.14,-.057,.058,.201],[arm,twist,fore,roll])
        # Apply the same upper-arm gradient through arm ornaments and the wrapped band.
        v=ids[vm[ids]==11]
        x=(to_game(p[v])-e)@norm(r-s)
        B[v]=table(x,[-.14,-.057,.058,.201],[arm,twist,fore,roll])
        v=np.where((vm==15)&(p[:,0]*side>0)&(involved(np.arange(len(p)),leg,leg+3)>0))[0]
        fleg=smooth(p[v,1],9.7,6.75)
        knee=smooth(p[v,1],10.8,6.25)
        q[v,0]-=side*.018*knee
        q[v,2]+=.033*smooth(p[v,1],6.25,1.41)+.010*knee
        # Include boot ribbons even though their source bones are not leg indices.
        v0=np.where((vm==15)&(p[:,0]*side>0)&(involved(np.arange(len(p)),948,957)>0))[0]
        q[v0,0]-=side*.018
        q[v0,2]+=.033*smooth(p[v0,1],6.25,1.41)+.010
        leg_data.append((v,thigh,lower,shin,fleg))
    anchors['arms']=arm_info
    # Map source transforms first. No cross-part surface lookup.
    for vid in [15,16]:
        v=verts[vid]
        B[v]=(T[i[v]]*w[v,:,None]).sum(1)
    for v,thigh,lower,shin,frac in leg_data:
        B[v,lower]=B[v,thigh]*frac
        B[v,thigh]*=1-frac
    # Body skin and garment at the waist share their axial deformation. The crotch
    # and hip rotate with the thighs only through the original leg weights.
    v=verts[15]
    mixsum=B[v][:,[23,32,90,91]].sum(1)
    B[np.ix_(v,[23,32,90,91])]=torso(p[v,1])[:,[23,32,90,91]]*mixsum[:,None]
    # Smooth the complete choker and skin together. PMX weights have a discontinuity
    # between millimetre-scale adjacent vertices where the head overlaps the collar.
    neck=v[(p[v,1]>15.85)&(np.abs(p[v,0])<.9)]
    yy=p[neck,1]
    fade=smooth(yy,15.85,16.28)*smooth(abs(p[neck,0]),.9,.44)
    B[neck]=mix(B[neck],table(yy,[15.86,16.32,16.86],[91,67,44]),fade)
    # Hip flex is gradual across the gluteal fold, the crotch and the inside
    # of the thighs. A smooth lateral bridge avoids a jump between 35 and 36.
    hips=v[(p[v,1]>8.71)&(p[v,1]<11.95)&(np.abs(p[v,0])<1.95)]
    x,y,z=p[hips].T
    # Upper thighs separate below the crotch. Fade into pelvis first at the
    # midline; never transfer the other leg's swing into an inner thigh.
    ipsi=(x>0).astype(float)
    moving=smooth(y,11.74,9.64)
    inside=np.clip((10.29-y)/1.41,0,1)
    moving*=inside+(1-inside)*np.clip(abs(x)/1.26,0,1)
    hip=np.zeros_like(B[hips]);hip[:,23]=1-moving
    hip[:,35]=moving*(1-ipsi);hip[:,36]=moving*ipsi
    B[hips]=mix(B[hips],hip,smooth(y,11.95,11.44)*smooth(y,8.71,9.0))
    for side,sh,a,tw,lo,rl in [(1,69,40,38,86,18),(-1,46,39,37,63,17)]:
        s0=np.array([side*.123,1.409,.016]);e0=np.array([side*.242,1.227,-.008])
        # Share a continuous clavicle-to-upper-arm transition even across UV islands.
        shoulder=v[(q[v,0]*side>.04)&(q[v,1]>1.27)&(q[v,1]<1.478)]
        x,y,z=q[shoulder].T
        ax=(q[shoulder]-s0)@norm(e0-s0)
        up=smooth(abs(x),.064,.177)
        target=mix(table(abs(x),[.046,.11],[91,sh]),table(ax,[.068,.161],[a,tw]),up)
        fade=smooth(y,1.27,1.334)*smooth(y,1.478,1.435)*smooth(abs(x),.04,.091)
        B[shoulder]=mix(B[shoulder],target,fade)
        # The inside and outside of the elbow use the same longitudinal parameter.
        el=v[(q[v,0]*side>.139)&(q[v,1]>1.08)&(q[v,1]<1.34)]
        a0=(q[el]-e0)@norm(e0-s0)
        fade=smooth(a0,-.114,-.065)*smooth(a0,.142,.075)
        B[el]=mix(B[el],table(a0,[-.14,-.057,.058,.201],[a,tw,lo,rl]),fade)
    # No independent bust movement behind the collar jewellery.
    for group in [0,2]:
        for vid in [15,16]:
            u=verts[vid];B[u,91]+=B[u,group];B[u,group]=0
    for vid in [0,1,3,4,5,6,7,8,9,18,20,21]:rigid(verts[vid],44)
    for vid in [11,12]:
        v=verts[vid];v=v[B[v].sum(1)==0]
        B[v]=panel(*p[v].T)
    # Mixed material 29 is classified by WHOLE connected components.
    for v in components(f[mat==29]):
        ids=i[v][w[v]>.001]
        x,y,z=p[v].T
        if np.isin(ids,range(771,948)).any():
            veil[v]=True
            continue
        if np.isin(ids,range(393,404)).any():
            # Narrow front drops are fastened at the sternum, free below the waist.
            B[v]=panel(x,y,np.full_like(z,-1.4))
        elif np.isin(ids,range(361,387)).any():
            B[v]=panel(x,y,np.maximum(1.32,z))
        else:B[v]=panel(x,y,z)
    for mid in [17,19]:
        for v in components(f[mat==mid]):
            x,y,z=p[v].T
            if y.max()<10:
                # Each rigid end piece inherits the underlying strap tip as a unit.
                tip=.69 if mid==17 else 1.36
                B[v]=panel(np.array([np.sign(x.mean())*tip]),np.array([9.57 if mid==17 else 6.16]),np.array([-2.1 if mid==17 else 3.7]))[0]
            elif mid==17 and y.mean()>14.05:rigid(v,91)
            else:B[v]=torso(y)
    # Bottles: use the source attachment for all disconnected metal, fluid and glass islands.
    for mid in [25,26,27,28]:
        for v in components(f[mat==mid]):
            ids=i[v][w[v]>.0001];groups=np.intersect1d(ids,[958,960,962])
            assert len(groups)==1
            b=int(groups[0]); bottles[v]=b
            if b==962:rigid(v,18)
            else:
                B[v]=torso(np.array([13.36]))[0]
                # Small lateral clearance for the back wall of both reservoirs.
                q[v,0]-=.0042
    for b in (958,960,962):
        v=np.where(bottles==b)[0]
        assert len(v)==538 and np.max(np.ptp(B[v],axis=0))<1e-9
        anchors['bottles'][str(b)]=dict(vertices=len(v),weights=weights(B[v[0]]))
    # Separate the plait and rear lock using their source PMX chains.
    g=f[mat==23]
    movable=involved(g,479,484).max(1)>1e-6
    braid=involved(g,496,502).max(1)>1e-6
    assert not (movable & braid).any()
    crown=g[~(movable|braid)]
    rigid(np.unique(crown),44)
    def plait(y):
        # Transition along the continuous woven strand. The root follows the head,
        # above the clavicle the neck shares torsion, and below it support is the
        # chest / ribs. The curl stays on the same side of the bodice when turning.
        return table(y,[11.96,13.68,15.39,16.31,17.22],[32,90,91,67,44])
    vb=np.unique(g[braid])
    B[vb]=plait(p[vb,1])
    B[vb]=mix(B[vb],np.eye(92)[[44]],1-np.clip(involved(vb,496,502),0,1))
    # A slight forward clearance allows the woven rope to pass over the shoulder.
    def gap(y):return .031*smooth(y,17.20,15.65)*smooth(y,10.4,12.5)
    def lateral(y):return .017*smooth(y,16.99,15.55)*smooth(y,13.68,15.08)
    q[vb,0]+=lateral(p[vb,1])
    q[vb,2]+=gap(p[vb,1])
    for c in components(f[mat==10]):
        height=float(p[c,1].mean())
        y=16.13 if height>15 else (13.98 if height>13.65 else 12.91)
        B[c]=plait(np.array([y]))[0]
        q[c,0]+=lateral(y)
        q[c,2]+=gap(y)
    anchors['braid_vertices']=len(vb)
    return g[~movable],g[movable]

def weights(r):
    return {str(z):round(float(r[z]),6) for z in np.where(r>1e-6)[0]}
def map_hair(g):
    # Both layers live on Body so the native skill hair switch, cloth motion
    # and flame material can never substitute an alternate mesh for Lily's.
    rear=np.unique(g)
    v=np.where(veil)[0]
    boundary=np.intersect1d(rear,np.where(B[:,44]==1)[0])
    seam=set(map(tuple,np.round(p[boundary],5)))
    boundary=np.array([z for z in rear if tuple(p[z].round(5)) in seam])
    # The roots follow the head, then transfer twist at the nape and fall
    # down the back. A wide veil spans both sides without inheriting arm swing.
    links=[32,90,91,67,44]
    B[rear]=table(q[rear,1],[.91,1.116,1.33,1.451,1.55],links)
    # Dampen torso yaw below the waist. The two light tails settle toward the
    # pelvis frame instead of swinging across the path of the trailing heel.
    y=q[v,1]
    low=table(y,[.76,.988,1.182,1.35],[23,32,90,91])
    high=table(y,[1.16,1.36,1.57],[91,67,44])
    B[v]=mix(low,high,smooth(y,1.16,1.47))
    rigid(boundary,44)
    # Open the drape behind the shoulders. Both layers rotate together from
    # the nape. Keep the seam fixed and relax the long tips toward gravity.
    moving=np.union1d(rear,v)
    y=q[moving,1].copy()
    theta=.20*smooth(y,1.55,1.32)*(1-.54*smooth(y,1.04,.41))
    assert np.all(theta[np.isin(moving,boundary)]==0)
    c,s=np.cos(theta),np.sin(theta)
    def tilt(values):
        u,v=values[:,1:].T
        return np.column_stack([values[:,0],u*c-v*s,u*s+v*c])
    pivot=np.array([0.,1.53,-.088])
    q[moving]=tilt(q[moving]-pivot)+pivot
    normal[moving]=tilt(normal[moving])
    # At the waist the lower lock runs along the inside of the left panel.
    # Give the two layers the same response to torso twist at this crossing.
    y=q[rear,1]
    B[rear]=mix(B[rear],table(y,[.76,.988,1.182,1.35],[23,32,90,91]),smooth(y,1.30,1.13))
    # Leave room for the bare shoulder and the metal ends of the rear belt.
    def clearances(xyz):
        x,y,z=xyz.T
        drape=veil[moving]
        dx=np.clip(x/.06,-1,1)*.060*smooth(y,1.07,.735)
        shoulder=.031*smooth(y,1.55,1.455)*smooth(y,1.22,1.375)*smooth(z,-.142,-.064)
        outer=.035*smooth(y,1.28,.90)+.012*smooth(y,1.59,1.51)*smooth(y,1.24,1.42)
        return xyz+np.column_stack([dx*drape,np.zeros_like(y),-np.where(drape,outer,shoulder)])
    # Apply the inverse transpose to the existing smooth/split normals.
    u=q[moving]
    eps=.00001
    jt=np.stack([(clearances(u+d)-clearances(u-d))/(2*eps) for d in eps*np.eye(3)],axis=1)
    assert np.linalg.det(jt).min()>.2
    normal[moving]=norm(np.linalg.solve(jt,normal[moving,:,None])[:,:,0])
    q[moving]=clearances(u)
    anchors['hair']={'boundary_vertices':len(boundary),'rear_vertices':len(rear),'veil_vertices':len(v),'flowers':len(verts[10])}

def weld(v,W):
    _,inverse,counts=np.unique(np.round(p[v],5),axis=0,return_inverse=True,return_counts=True)
    avg=np.zeros((len(counts),W.shape[1]))
    np.add.at(avg,inverse,W[v])
    W[v]=avg[inverse]/counts[inverse,None]
    pos=np.zeros((len(counts),3));np.add.at(pos,inverse,q[v])
    q[v]=pos[inverse]/counts[inverse,None]
def four(W):
    ids=np.argsort(-W,axis=1,kind='stable')[:,:4]
    amounts=np.take_along_axis(W,ids,axis=1).copy()
    amounts[amounts<1.e-6]=0
    assert amounts.sum(1).min()>.88
    ids[amounts==0]=0
    return ids,amounts/amounts.sum(1)[:,None]
def tangent(P,N,U,F):
    # Project-aware tangent frame. Degenerate UVs fall back to a perpendicular axis.
    a,b,c=F.T
    e1,e2=P[b]-P[a],P[c]-P[a]
    d1,d2=U[b]-U[a],U[c]-U[a]
    det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    s=np.sign(det)[:,None]
    tang=norm((e1*d2[:,1,None]-e2*d1[:,1,None])*s)
    bit=norm((e2*d1[:,0,None]-e1*d2[:,0,None])*s)
    t=np.zeros_like(P);z=np.zeros_like(P)
    for v in F.T:np.add.at(t,v,tang);np.add.at(z,v,bit)
    t-=N*(t*N).sum(1)[:,None]
    bad=np.linalg.norm(t,axis=1)<1.e-8
    t[bad]=np.cross(N[bad],np.eye(3)[np.argmin(abs(N[bad]),axis=1)])
    t=norm(t)
    sign=np.where((np.cross(N,t)*z).sum(1)<0,-1,1)
    return np.c_[t,sign]

def blend(g,w):
    b=np.empty((len(w),8),dtype='<f4')
    b[:,:4]=w
    b[:,4:].view('<u4')[:]=g
    return b
def export(part,sections,W):
    indices=[];materials=[];offset=0
    full=[]
    for section,entries in sections.items():
        ib=[]; start=0
        for mid,label,g in entries:
            v=np.unique(g)
            assert len(v)>0
            local=np.searchsorted(v,g)+offset
            ib.append(local);indices.append(v);full.append(local)
            materials.append(dict(id=mid,name=label,part=part,section=section,offset=offset,vertices=len(v),first=start,count=int(g.size)))
            start+=g.size;offset+=len(v)
        np.concatenate(ib).astype('<u4').tofile(MOD/(part+section+'.ib'))
    v=np.concatenate(indices);g=np.concatenate(full)
    # Duplicate the 53 shared PMX vertices at the crown / locks draw split.
    u,count=np.unique(v,return_counts=True)
    assert np.sum(count==2)==53 and count.max()==2 and np.all(W[u[count==2],44]==1)
    P=q[v];N=normal[v];U=uv[v]
    PNT=np.c_[P,N,tangent(P,N,U,g)].astype('<f4')
    PNT.tofile(MOD/(part+'Position.buf'))
    color=np.tile([255,128,128,70],(len(v),1)).astype('u1')
    color[np.isin(vm[v],[0,1,3,4,5,6,7,8,9]),3]=12
    color[np.isin(vm[v],[21,23]),3]=68
    color[np.isin(vm[v],[16,28,29]),3]=0
    stream=np.empty((len(v),3),dtype='<f4')
    stream[:,0:1].view('u1')[:]=color
    stream[:,1:]=U
    stream.tofile(MOD/(part+'Texcoord.buf'))
    ids,ww=four(W[v])
    blend(ids,ww).tofile(MOD/(part+'Blend.buf'))
    if part=='Body':
        fallback=W[v].copy()
        # Without a compatible skinning shader retain pelvis support plus mild
        # matching thigh flex. Never index unobserved bones in the game's buffer.
        for k in range(6,10):
            fallback[:,23]+=fallback[:,k]*.69
            fallback[:,35+k%2]+=fallback[:,k]*.31
            fallback[:,k]=0
        # Fallback has no pivot correction. Attenuate distal curls so tiny
        # finger edges cannot inherit the entire donor knuckle offset.
        for digit,hand in [(47,64),(70,87)]:
            vv=np.where(np.sum(fallback[:,digit:digit+15],axis=1)>0)[0]
            for fg in range(digit,digit+15,3):
                idx=np.array([fg,fg+1,fg+2])
                src=fallback[np.ix_(vv,idx)]
                fallback[np.ix_(vv,idx)]=src@np.array([[.28,.0,.0],[.37,.07,.0],[.49,.1,.025]])
                fallback[vv,hand]+=src@np.array([.72,.56,.385])
        blend(*four(fallback)).tofile(MOD/'BodyFallback.buf')
    np.savez_compressed(WORK/(part+'Map.npz'),source=v,bottles=bottles[v],material=vm[v],faces=g)
    return materials

if __name__=='__main__':
    p,w,i,f,mat,n,uv,j=source()
    verts={m:np.unique(f[mat==m]) for m in range(34)}
    vm=np.full(len(p),-1,int)
    for m,v in verts.items():vm[v]=m
    q=to_game(p); normal=n*[1,1,-1]
    B=np.zeros((len(p),92))
    veil=np.zeros(len(p),bool);bottles=np.zeros(len(p),int);leg_data=[]
    anchors={'bottles':{}}
    crown,locks=map_body()
    map_hair(locks)
    def entry(m,name,g=None):return (m,name,f[mat==m] if g is None else g)
    dress=f[(mat==29)&~veil[f].any(1)];train=f[(mat==29)&veil[f].any(1)]
    body={'Head':[entry(20,'HeadFlowers'),entry(18,'VeilComb')],
        'Body':[entry(15,'SkinBoots'),entry(9,'Face'),entry(0,'Sclera'),entry(8,'LidWhite'),
                entry(1,'Iris'),entry(3,'EyeLight'),entry(4,'Teeth'),entry(5,'Tongue'),entry(6,'BrowMouth'),
                entry(7,'Lashes'),entry(21,'Bangs'),entry(23,'CrownBraid',crown),entry(10,'BraidFlowers'),
                entry(23,'Locks',locks),entry(29,'Veil',train)],
        'Dress':[entry(11,'Coat'),entry(12,'BeltLoop'),entry(14,'Lining'),entry(13,'Sleeve'),entry(17,'BowPendants'),
                 entry(19,'BackClasps'),entry(25,'BottleCaps'),entry(26,'BeltLiquid'),entry(27,'WristLiquid'),
                 entry(16,'Star'),entry(28,'Glass'),entry(29,'SkirtRibbons',dress)]}
    for entries in body.values():
        for mid,name,g in entries:
            v=np.unique(g)
            assert np.allclose(B[v].sum(1),1,atol=1e-5),(mid,name,v[B[v].sum(1)<.99][:6],B[v].sum(1).min(),B[v].sum(1).max())
            weld(v,B)
    joint_table=anchors['finger_pivots']['70']
    # Positive-X source, mirrored by the shader for the opposite hand.
    shader=MOD/'Skirt.hlsl'
    prev=shader.read_text(encoding='ascii')
    if '// finger pivots begin' in prev:
        pre,shader_tail=prev.split('// finger pivots begin')
        shader_tail=shader_tail.split('// finger pivots end')[1]
        init=',\n'.join('    float3('+','.join(map(str,point))+')' for point in joint_table)
        shader.write_text(pre+'// finger pivots begin\nstatic const float3 fingerPivot[15]={\n'+init+'\n};\n// finger pivots end'+shader_tail,encoding='ascii')
    rows=export('Body',body,B)
    assert sum(r['count'] for r in rows)==158814*3
    anchors['materials']=rows
    anchors['source_scale']=SCALE
    (WORK/'Binding.json').write_text(json.dumps(anchors,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print([(a,sum(r['vertices'] for r in rows if r['part']==a)) for a in ['Body']],anchors['hair'],anchors['bottles'])
