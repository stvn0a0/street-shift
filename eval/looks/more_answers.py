"""Throwaway: how to answer more of the slide, and whether those answers hold on the 27 used hills (middle squares)."""
import io,contextlib,sys,numpy as np
src=open("eval/looks/slide_wide.py",encoding="utf-8").read().replace("(400,800,1500,9999)","(1500,)")
with contextlib.redirect_stdout(io.StringIO()): exec(src)
from eval.gate_b2 import judge_hill,load,CHOICE,usual_scale
from eval.set_bars import mixed_table
from streetshift.areas import AREAS
from streetshift.dataset import join
from streetshift.nearby import split_ground,level,rows,nearby_scale
from streetshift.nearby import TwoWay
i=contains_xy(outs[0],E,N)&land; big=i&(np.hypot(*left.T)>1)
print("slide bars at usual width, middle and quarter to three quarters: E",np.quantile(bars[i,0]*3.2,[.1,.25,.5,.75,.9]).round(2),"S",np.quantile(bars[i,1]*3.2,[.1,.25,.5,.75,.9]).round(2))
hills=[]
used=[join([mixed_table(a.name)]) for a in AREAS if a.split not in("new","reserve")]; new=[join([mixed_table(a.name)]) for a in AREAS if a.split=="new"]
for n,t in enumerate(used+new):
    r,u=(TwoWay().fit(used[:n]+used[n+1:]),3.2) if n<15 else load(CHOICE)
    mid,ring=split_ground(t); t=level(t,ring); s=nearby_scale(rows(t,ring),r,u); q=rows(t,mid); hills.append((r.bars(q)*s,np.abs(q.error_m),(np.abs(q.shift)<=16).all(1)&~q.blank))
def row(name,ok,right):
    v=[(right(b,e)[ok(b)&k].mean() if (ok(b)&k).any() else np.nan,(ok(b)&k).mean()) for b,e,k in hills]; v=np.array(v); o,w=v[:15],v[15:]
    print(f"{name:34s} slide answered {(ok(bars*3.2)&ok0)[i].mean():.0%} | old hills right {np.nanmean(o[:,0]):.1%}, {np.sum(o[:,0]>=.8)}/15 over 80%, answered {o[:,1].mean():.0%} | new right {np.nanmean(w[:,0]):.1%}, {np.sum(w[:,0]>=.8)}/12, answered {w[:,1].mean():.0%}")
both=lambda b,e:(e<=b).all(1); south=lambda b,e:e[:,1]<=b[:,1]
for c in (1.5,2,2.5,3,4): row(f"both ways, bars up to {c} m",lambda b:(b<=c).all(1),both)
for c in (.75,1,1.5,2): row(f"north-south only, up to {c} m",lambda b:b[:,1]<=c,south)
