"""Throwaway: what predicts a place's error? Raw pairs, no added shifts, 15 used areas."""
import numpy as np, warnings; warnings.filterwarnings("ignore")
from numpy.linalg import lstsq
from streetshift.areas import AREAS
from streetshift.dataset import around_field, fit_plane, grid_points, grid_axis, neighbor_gap, plane_at, wide_signs
from streetshift.fetch import PX, load_area, area_grid, SIDE
from streetshift.mask import still_ground, heights
from streetshift.match import match
A=[]
for a in AREAS:
    P={y:load_area(a,y) for y in (2020,2022,2024)}; ok=still_ground(a); x,y=grid_points(P[2022].shape); n=len(grid_axis(SIDE))
    def pair(p,q):
        m=match(P[p],P[q],x,y); use=ok[y,x]&(m.ratio>1.5); s=(m.shift-plane_at(fit_plane(x[use],y[use],m.shift[use]),x,y))
        to=np.rint(m.shift).astype(int); back=match(P[q],P[p],x+to[:,0],y+to[:,1]).shift
        near=np.stack([m.ratio.clip(.05),np.hypot(*(m.shift+back).T)+.05,neighbor_gap(m.shift,n,n)+.05],1)
        w=wide_signs(around_field(m.shift,m.ratio,n,n,np.arange(len(x))))
        return s*PX,np.log(np.concatenate([near,w+.05],1)),m.ratio
    try: main_,old,far=pair(2022,2024),pair(2020,2022),pair(2020,2024)
    except ValueError as e: print(a.name,e); continue
    e,f,g=area_grid(a); h=heights(e,f,g); gy,gx=np.gradient(np.nan_to_num(h),10.); r=(y*PX/10).astype(int).clip(0,h.shape[0]-1); c=(x*PX/10).astype(int).clip(0,h.shape[1]-1)
    from scipy.ndimage import uniform_filter as uf
    ge,gs=uf(gx,8)[r,c],uf(gy,8)[r,c]
    err=main_[0]; clo=old[0]+err-far[0]
    k=ok[y,x]; good=k&(main_[2]>1.5)&(old[2]>1.5)&(far[2]>1.5)
    A.append(dict(x=x[k],y=y[k],two=(far[0]-old[0])[k],b2=far[1][k],b3=old[1][k],n=a.name,s=a.split,err=err[k],base=main_[1][k],old=np.log(np.hypot(*old[0].T)+.05)[k,None],clo=np.log(np.hypot(*clo.T)+.05)[k,None],slope=np.stack([np.abs(ge),np.abs(gs),np.hypot(ge,gs)],1)[k]))
    big=good&(np.hypot(*err.T)>1)
    0 and print(f"{a.name:24s} clear in all 3 pairs {good.mean():.0%} | E err sd {err[good,0].std():.2f} closure sd {clo[good,0].std():.2f} | big errors {big.sum()}, of them closing within .3 m {np.mean(np.hypot(*clo[big].T)<.3) if big.any() else np.nan:.0%} | corr E err 22-24 with 20-22 {np.corrcoef(err[good,0],old[0][good,0])[0,1]:.2f} | with slope E {np.corrcoef(err[good,0],ge[good])[0,1]:.2f} | |err| vs |old| {np.corrcoef(np.hypot(*err[good].T),np.hypot(*old[0][good].T))[0,1]:.2f}, vs steepness {np.corrcoef(np.hypot(*err[good].T),np.hypot(ge,gs)[good])[0,1]:.2f}",flush=True)

rng=np.random.default_rng(0); L=lambda e:np.log(np.abs(e)+.05); S=np.arange(1,15,.1)
def f(M,m,s): Z=(M-m)/s; return np.concatenate([np.ones((len(M),1)),Z,Z**2],1)
def model(tr,E,X):
    Z=np.concatenate([X[q] for q in tr]); m,s=Z.mean(0),Z.std(0)+1e-9; F=f(Z,m,s)
    w=np.linalg.solve(F.T@F+1e-6*np.eye(F.shape[1]),F.T@np.concatenate([L(E[q]) for q in tr]))
    return lambda q:np.exp((f(X[q],m,s)@w).clip(-5,5))
def curve(b,e):
    need=(np.abs(e)/b).max(1); most=(1.5/b).min(1); out=[]  # right from this scale up; refused above this one
    for s in S:
        k=s<=most; out.append(((need[k]<=s).mean() if k.sum()>20 else 1.,k.mean()))
    return np.array(out)
def loao(E,X,title,rules,cv=True):
    N=len(A); R={r:[] for r in rules}
    for i in range(N):
        o=[j for j in range(N) if j!=i]
        if cv: C=np.array([curve(model([q for q in o if q!=j],E,X)(j),E[j]) for j in o])
        else: g=model(o,E,X); C=np.array([curve(g(j),E[j]) for j in o])
        me=curve(model(o,E,X)(i),E[i])
        for r in rules:
            ok=C[:,:,0].mean(0)>=.9 if r=="mean90" else (C[:,:,0]>=.8).mean(0)>=.9 if r=="9 of 10 areas over 80" else C[:,:,0].min(0)>=.8
            z=np.flatnonzero(ok); R[r].append(me[z[0]] if len(z) else (np.nan,0))
    for r,v in R.items():
        v=np.array(v); print(f"{title:28s} {r:22s} inside {np.nanmean(v[:,0]):.1%} worst {np.nanmin(v[:,0]):.0%} under80 {(v[:,0]<.8).sum()}/{N} answers {v[:,1].mean():.0%}",flush=True)
base=[d["base"] for d in A]; one=[d["err"] for d in A]; both=[(d["err"]+d["two"])/2 for d in A]; allx=[np.concatenate([d["base"],d["b2"],d["b3"]],1) for d in A]

def first(c,t=.9): z=np.flatnonzero(c>=t); return z[0] if len(z) else len(S)-1
for half_km in (.5,.75,1.):
    T={k:[] for k in ("usual","ring","wider of both","halfway")}
    for i in range(len(A)):
        o=[j for j in range(len(A)) if j!=i]; g=model(o,one,base); C=np.mean([curve(g(j),one[j])[:,0] for j in o],0); b=g(i); d=A[i]
        far=np.maximum(abs(d["x"]-2500),abs(d["y"]-2500))*PX/1000; mid,ring=far<half_km,far>half_km+.1
        u,r=first(C),first(curve(b[ring],one[i][ring])[:,0]); m=curve(b[mid],one[i][mid])
        for k,z in (("usual",u),("ring",r),("wider of both",max(u,r)),("halfway",int(round((u+r)/2)))): T[k].append(m[z])
    print(f"middle {2*half_km:.1f} km square")
    for k,v in T.items(): v=np.array(v); print(f"  {k:14s} inside {v[:,0].mean():.1%} spread {v[:,0].std():.1%} worst {v[:,0].min():.0%} under80 {(v[:,0]<.8).sum()}/15 answers {v[:,1].mean():.0%} | "+" ".join(f"{d['n'].split()[0][:5]}{a:.0%}" for d,(a,_) in zip(A,v)),flush=True)
