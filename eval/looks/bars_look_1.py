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
    A.append(dict(n=a.name,s=a.split,err=err[k],base=main_[1][k],old=np.log(np.hypot(*old[0].T)+.05)[k,None],clo=np.log(np.hypot(*clo.T)+.05)[k,None],slope=np.stack([np.abs(ge),np.abs(gs),np.hypot(ge,gs)],1)[k]))
    big=good&(np.hypot(*err.T)>1)
    print(f"{a.name:24s} clear in all 3 pairs {good.mean():.0%} | E err sd {err[good,0].std():.2f} closure sd {clo[good,0].std():.2f} | big errors {big.sum()}, of them closing within .3 m {np.mean(np.hypot(*clo[big].T)<.3) if big.any() else np.nan:.0%} | corr E err 22-24 with 20-22 {np.corrcoef(err[good,0],old[0][good,0])[0,1]:.2f} | with slope E {np.corrcoef(err[good,0],ge[good])[0,1]:.2f} | |err| vs |old| {np.corrcoef(np.hypot(*err[good].T),np.hypot(*old[0][good].T))[0,1]:.2f}, vs steepness {np.corrcoef(np.hypot(*err[good].T),np.hypot(ge,gs)[good])[0,1]:.2f}",flush=True)
def test(keys):
    X=[np.concatenate([d[k] for k in keys],1) for d in A]; res=[]
    for i in range(len(A)):
        o=[j for j in range(len(A)) if j!=i]
        def bars(tr,j):
            Z=np.concatenate([X[q] for q in tr]); m,s=Z.mean(0),Z.std(0)+1e-9; t=np.concatenate([np.log(np.abs(A[q]["err"])+.05) for q in tr]); f=lambda M:np.concatenate([np.ones((len(M),1)),(M-m)/s,((M-m)/s)**2],1)
            return [np.exp(f(X[v]).clip(-9,9)@lstsq(f(Z),t,rcond=None)[0]) for v in j]
        bo=bars(o,o); bi=bars(o,[i])[0]
        st=lambda b,d,s:(lambda k:((np.abs(d["err"])[k]<=s*b[k]).all(1).mean() if k.any() else np.nan,k.mean()))((s*b<=1.5).all(1))
        for s in np.arange(1,12,.05):
            if np.nanmean([st(b,A[j],s)[0] for b,j in zip(bo,o)])>=.9: break
        res.append(st(bi,A[i],s))
    r=np.array(res); print(f"{'+'.join(keys):20s} left-out inside {r[:,0].mean():.1%} worst {r[:,0].min():.0%} under 80%: {(r[:,0]<.8).sum()}/{len(r)} | answers {r[:,1].mean():.0%} | "+" ".join(f"{d['n'].split()[0][:5]}{a:.0%}/{b:.0%}" for d,(a,b) in zip(A,r)),flush=True)
for k in (["base"],["base","old"],["base","clo"],["base","slope"],["base","old","clo","slope"]): test(k)
