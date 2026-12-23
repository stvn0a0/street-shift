"""One look after the go-on check, not a test: why did La Canada drop? python -m eval.looks.why_la_canada"""
import dataclasses, numpy as np
from eval.gate_b2 import *
from eval.set_bars import mixed_table
from streetshift.areas import USED
from streetshift.dataset import fit_plane, plane_at
from streetshift.fetch import PX, SIDE
A=[join([mixed_table(a.name)]) for a in USED]
rule=TwoWay().fit(A); print("columns: name | middle bias E,S (m) after ring tilt | with tilt from all ground (as in the photos' own fit) | right share of answers at width 3.2: ring tilt, all-ground tilt, ring with south, constant offset only from ring")
for t in A:
    m,r=split_ground(t); e,s=(t.x-SIDE/2)*PX,(t.y-SIDE/2)*PX; far=np.maximum(abs(e),abs(s)); full=(far>850)&np.isin(versions(t),(6,7))
    clear=t.ratio>1.5; out=[]
    c=t.error_m-np.median(t.error_m[r&clear],0)
    for q in (level(t,r).error_m,t.error_m,level(t,full).error_m,c):
        mm=rows(dataclasses.replace(t,error_m=q),m); a=answer(mm,rule,3.2); out.append((np.median(mm.error_m[mm.ratio>1.5],0),inside(mm,a)[a.answered].mean()))
    print(f"{t.area[0]:24s} {out[0][0].round(2)} | {out[1][0].round(2)} | "+" ".join(f"{o[1]:.0%}" for o in out),flush=True)
t=next(t for t in A if t.area[0]=="La Canada foothills"); k=np.isin(versions(t),(6,7))&(t.ratio>1.5); c=((t.x-t.x.min())//64).astype(int)
print("La Canada, middle east-west leftover (m) by column of patches, west to east:"," ".join(f"{i}:{np.median(t.error_m[k&(c==i),0]):+.2f}" for i in range(76)))
