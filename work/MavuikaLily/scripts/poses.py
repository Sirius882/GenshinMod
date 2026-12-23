"""Measure actual buffer deformations. Pivots are approximated from the author's reference mesh."""
from pathlib import Path
import numpy as np,json
from check_skirt import warp,rotate
WORK=Path(__file__).resolve().parents[1]; MOD=WORK/'Mod'; TMP=WORK.parents[1]/'temp/MavuikaLily'
rows=json.loads((WORK/'Binding.json').read_text(encoding='utf8'))['materials']

def transform(axis,degrees,p):
    r=rotate(axis,degrees)
    r[:3,3]=np.array(p)-r[:3,:3]@p
    return r

NATIVE_JOINTS=[(.392,.989,.036),(.392,.979,.048),(.389,.96,.065),(.438,.954,.025),(.454,.933,.031),(.464,.914,.035),(.443,.95,-.001),(.459,.93,-.001),(.474,.907,-.001),(.440,.952,-.025),(.451,.937,-.029),(.467,.915,-.035),(.424,.962,-.043),(.434,.947,-.05),(.442,.932,-.057)]
def pose(bend=0,twist=0,turn=0,leg=0,knee=0,lift=0,elbow=0,wrist=0,hair=0,curl=0):
    b=np.repeat(np.eye(4)[None],92,axis=0)
    h=b[:43].copy()
    for g,y in [(32,1.075),(90,1.157),(91,1.24)]:
        b[g]=b[{32:23,90:32,91:90}[g]]@transform(0,bend/3,(0,y,.05))@transform(1,twist/3,(0,y,.05))
    b[67]=b[91]@transform(1,turn*.32,(0,1.46,.03))
    b[44]=b[67]@transform(1,turn*.68,(0,1.534,.027))
    h[:]=b[44]
    for s,clav,upper,ut,fore,ft,hand,fing,thigh,tt,shin,foot,toe,lock in [
        (-1,46,39,37,63,17,64,47,35,65,45,62,66,5),(1,69,40,38,86,18,87,70,36,88,68,85,89,19)]:
        b[clav]=b[91]@transform(2,s*lift*.12,(.04*s,1.437,.03))
        b[upper]=b[ut]=b[clav]@transform(2,s*lift*.88,(s*.13,1.401,.013))
        b[fore]=b[ut]@transform(0,-elbow,(s*.233,1.24,-.005))
        b[ft]=b[fore]@transform(1,wrist*.3,(s*.239,1.228,-.005))
        b[hand]=b[ft]@transform(0,wrist,(s*.38,1.031,-.005))
        for finger in range(5):
            last=b[hand]
            for j in range(3):
                x,y,z=NATIVE_JOINTS[finger*3+j]
                last=last@transform(2,-s*curl*(.5 if finger==0 else 1),(s*x,y,z))
                b[fing+finger*3+j]=last
        b[thigh]=b[tt]=transform(0,s*leg,(s*.078,1.0,.044))
        b[shin]=b[tt]@transform(0,knee if s*leg<=0 else knee*.18,(s*.063,.57,.041))
        b[foot]=b[toe]=b[shin]
        last=b[44]
        for j,(y,z) in enumerate([(1.58,-.053),(1.424,-.098),(1.223,-.15),(1.063,-.236),(.877,-.27),(.713,-.31)]):
            last=last@transform(2,hair*(.37 if j==0 else .16),(s*.105,y,z))
            h[lock+j]=last
    last=b[44]
    for j,(y,z) in enumerate([(1.57,.03),(1.47,.044),(1.37,.10),(1.26,.12)]):
        last=last@transform(2,-hair*.27,(.106,y,z));h[35+j]=last
    return b,h

def cases():
    yield 'rest',{}
    for s in [-1,1]:
        for key,angle in [('bend',30),('twist',35),('turn',50),('hair',24),('wrist',28),('leg',32)]:
            yield key+str(angle*s),{key:angle*s}
        yield 'stride'+str(s),dict(leg=40*s,knee=46,twist=18*s,elbow=26,hair=15*s)
        yield 'run'+str(s),dict(leg=55*s,knee=70,twist=25*s,elbow=67,bend=20,hair=26*s)
        yield 'turn_sway'+str(s),dict(twist=25*s,turn=38*s,hair=-24*s)
    for e in [30,64,92]:yield 'elbow'+str(e),dict(elbow=e)
    for e in [30,60,105]:yield 'lift'+str(e),dict(lift=e)
    yield 'idle',dict(lift=-21,elbow=12)
    yield 'grip',dict(wrist=23,curl=37,elbow=46)
    yield 'cast',dict(lift=72,elbow=45,wrist=-12,turn=31,twist=28,hair=-16)
    yield 'ride',dict(lift=21,elbow=64,bend=31,leg=62,knee=80)
def mesh(part,suffix='Blend'):
    pos=np.fromfile(MOD/(part+'Position.buf'),'<f4').reshape(-1,10)[:,:3].astype(float)
    buf=np.fromfile(MOD/(part+suffix+'.buf'),'<f4').reshape(-1,8)
    vf=[];section={}
    for r in rows:
        if r['part']!=part:continue
        f=np.fromfile(MOD/(part+r['section']+'.ib'),'<u4')[r['first']:r['first']+r['count']].reshape(-1,3)
        section[r['name']]=f;vf.append(f)
    f=np.concatenate(vf)
    edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    lengths=np.linalg.norm(pos[edges[:,0]]-pos[edges[:,1]],axis=1)
    assert lengths.min()>0
    return pos,buf[:,4:].view('u4').copy(),buf[:,:4].copy(),section,edges,lengths
def skin(m,transforms):
    pos,ids,w=m[:3]
    t=np.einsum('ij,ijkl->ikl',w,transforms[ids])
    return np.einsum('ijk,ik->ij',t[:,:,:3],pos)+t[:,:,3]
def test():
    TMP.mkdir(parents=True,exist_ok=True)
    body,hair,back=mesh('Body'),mesh('Hair'),mesh('Body','Fallback')
    maps=[np.load(WORK/(part+'Map.npz')) for part in ['Body','Hair']]
    _,bi,hi=np.intersect1d(maps[0]['source'],maps[1]['source'],return_indices=True)
    results=[]
    for z,m in enumerate([body,hair]):
        t=maps[z]['material'];ids=m[1];w=m[2]
        def restrict(mask,groups):
            assert np.isin(ids[mask][w[mask]>0],groups).all()
        if not z:
            restrict(np.isin(t,[0,1,3,4,5,6,7,8,9,18,20,21]),[44])
            restrict((t==10)|(t==23),[32,90,91,67,44])
            restrict(np.isin(t,[13,14])&(m[0][:,0]>0),[40,38,86,18])
            restrict(np.isin(t,[13,14])&(m[0][:,0]<0),[39,37,63,17])
            restrict(t==17,[6,7,23,32,90,91]);restrict(t==19,[8,9,23,32,90,91])
            for k in [958,960,962]:
                ok=maps[z]['bottles']==k
                assert ok.sum()==538 and len(np.unique(np.c_[ids[ok],w[ok]],axis=0))==1
            restrict(maps[z]['bottles']==962,[18]);restrict(np.isin(maps[z]['bottles'],[958,960]),[90,91])
        else:
            restrict(t==29,[5,6,7,8,9,10,19,20,21,22,23,24,42])
    with warp((MOD/'Skirt.hlsl').read_bytes()) as dispatch:
        for name,params in cases():
            b,h=pose(**params)
            if name=='ride':
                for group in [36,88,68,85,89]:
                    b[group]=transform(0,-62,(.078,1,.044))
                    if group in (68,85,89):b[group]=b[group]@transform(0,80,(.063,.57,.041))
            live=dispatch(np.ascontiguousarray(b[:,:3],dtype='<f4')).astype(float)
            rec={'case':name}
            pp=[]
            for key,m,mat in [('Body',body,live),('Hair',hair,h[:,:3]),('Fallback',back,b[:,:3])]:
                v=skin(m,mat);e,l=m[4:];pp.append(v)
                ratios=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)/l
                worst=e[np.argmax(ratios)]
                row=next(r for r in rows if r['part']==('Hair' if key=='Hair' else 'Body') and r['offset']<=worst[0]<r['offset']+r['vertices'])
                rec[key]={'max_ratio':round(float(ratios.max()),5),'over_2':int((ratios>2).sum()),'over_1_6':int((ratios>1.6).sum()),'worst':row['name'],'edge':worst.tolist()}
                if ratios.max()>1.85:print(name,key,rec[key],m[0][worst].round(4).tolist(),m[1][worst].tolist(),m[2][worst].round(3).tolist())
            rec['split_seam_max_m']=float(np.max(np.linalg.norm(pp[0][bi]-pp[1][hi],axis=1)))
            assert rec['split_seam_max_m']<1.e-6
            results.append(rec)
            np.savez(TMP/(name+'.npz'),Body=pp[0],Hair=pp[1],Fallback=pp[2])
    peaks={key:max(r[key]['max_ratio'] for r in results) for key in ['Body','Hair','Fallback']}
    assert max(peaks.values())<2,peaks
    print('POSES',len(results),peaks)
    (WORK/'PoseValidation.json').write_text(json.dumps(dict(poses=len(results),worst=peaks,shared_root_vertices=len(bi),
        pivots='Approximated from the MavuikaMod bind pose. The live palette uses D3D11 WARP with the shipped CS.',game_tested=False,results=results),indent=2)+'\n',encoding='utf8')
if __name__=='__main__':test()
