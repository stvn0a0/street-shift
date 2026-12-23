"""Throwaway: wide photos of the slide, frozen bars. No markers. How much of the slide gets an answer?"""
import json,numpy as np
from types import SimpleNamespace as NS
from shapely import contains_xy
from shapely.geometry import shape
from shapely.ops import unary_union
from eval.gate_b2 import CHOICE,load
from streetshift.dataset import around_field,fit_plane,grid_axis,neighbor_gap,plane_at,plane_terms,wide_signs
from streetshift.match import match
from streetshift.nearby import WIDTHS
D="data/slide/"; X0,Y1,PX=371000,3738200,.6
a,b=(np.load(D+f"g{y}.npy") for y in (2022,2024)); a,b=a.astype(np.float32),b.astype(np.float32); print(a.shape)
geo=lambda p:unary_union([shape(f["geometry"]).buffer(0) for f in json.load(open(p))["features"] if f["geometry"]])
outs=[geo(f"data/outline/rpv{i}.geojson") for i in range(3)]; city=unary_union(outs); old=geo(D+"cgs10.geojson"); dem=np.load(D+"dem.npy")
xs,ys=grid_axis(a.shape[1]),grid_axis(a.shape[0]); x,y=(v.ravel() for v in np.meshgrid(xs,ys)); E,N=X0+x*PX,Y1-y*PX
land=dem[(y*PX/10).astype(int).clip(0,479),(x*PX/10).astype(int).clip(0,559)]>8
m=match(a,b,x,y); to=np.rint(m.shift).astype(int); back=match(b,a,(x+to[:,0]).clip(88,a.shape[1]-89),(y+to[:,1]).clip(88,a.shape[0]-89)).shift
R,C=len(ys),len(xs); gap=neighbor_gap(np.where(m.ratio[:,None]>0,m.shift,np.nan),R,C); w=wide_signs(around_field(m.shift,m.ratio,R,C,np.arange(len(x))))
t=NS(ratio=m.ratio,back_px=np.hypot(*(m.shift+back).T),neighbor_px=np.nan_to_num(gap,nan=9),wide_signs=w,blank=m.ratio==0)
rule,usual=load(CHOICE); bars=rule.bars(t)
still=land&~contains_xy(city.buffer(150),E,N)&~contains_xy(old.buffer(50),E,N); near=np.zeros(len(x),bool)
for reach in (400,800,1500,9999):
    near=still&contains_xy(city.buffer(150+reach),E,N); use=near&(m.ratio>1.5); plane=fit_plane(x[use],y[use],m.shift[use]); left=(m.shift-plane_at(plane,x,y))*PX
    T=plane_terms(x[near],y[near]); inv=np.linalg.pinv(T.T@T/len(T)); ok0=(np.abs(m.shift)<=16).all(1)&~t.blank; r=[]
    for s in WIDTHS:
        k=near&ok0&(bars*s<=1.5).all(1); r.append((np.abs(left)<=bars*s).all(1)[k].mean())
    f=np.flatnonzero(np.array(r)>=.9); s=max(usual,WIDTHS[f[0]]) if len(f) else np.nan; ans=ok0&(bars*s<=1.5).all(1)
    print(f"still ground to {reach} m: {near.sum()} patches, width {s:.1f} (usual {usual}), right at usual {r[22]:.1%}, still answered {ans[near].mean():.0%}")
    for n,o in (("complex",outs[0]),("rpv1",outs[1]),("rpv2",outs[2]),("all",city)):
        i=contains_xy(o,E,N)&land; P=plane_terms(x[i],y[i]); st=np.sqrt(np.einsum("ij,jk,ik->i",P,inv,P)); mv=np.hypot(*left[i].T); big=ans[i]&(mv>1)
        print(f"   {n:8s} {i.sum():4d} patches | stretch max {st.max():.1f}, 90% {np.quantile(st,.9):.1f} | answered {ans[i].mean():.0%} | answered patches seen moving over 1 m {big.sum()} | median bars there {np.median(bars[i][ans[i]]*s,0).round(2)}")
