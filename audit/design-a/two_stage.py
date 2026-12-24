"""Exact two-stage error rates for design A. No simulation: sums over all outcomes."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'evals'))
import stats as s
from itertools import accumulate
SOFT=[3,3,4,4,4,5,5,5]; TASK=[8]
def dist(sizes,p,icc):
    d=[1.0]
    for n in sizes: d=s.convolve(d,s.beta_binom(n,p,icc))
    return d
def two_stage(unit,reps,pn,po,icc,fail1,pass1,c2,extra_new,extra_old):
    """unit: checks per rewrite over one round of fixtures. Stage 1: reps rounds each arm.
    fail if old-new>=fail1; pass if old-new<=pass1; else add rounds; final fail if rate gap>=c2 (in stage-1-size units).
    returns (P fail, P escalate)"""
    o1,n1=dist(unit*reps,po,icc),dist(unit*reps,pn,icc)
    n2=dist(unit*extra_new,pn,icc); cn=[0]+list(accumulate(n2)); o2=dist(unit*extra_old,po,icc) if extra_old else [1.0]
    N=len(o1)-1; kn=(reps+extra_new)/reps; ko=(reps+extra_old)/reps
    fail=esc=0.0
    for o,po_ in enumerate(o1):
        for n,pn_ in enumerate(n1):
            w=po_*pn_
            if w<1e-15: continue
            d=o-n
            if d>=fail1: fail+=w
            elif d>pass1:
                esc+=w
                for x,px in enumerate(o2):
                    # new total/kn <= old total/ko - c2
                    lim=((o+x)/ko-c2)*kn-n
                    k=int(lim//1+1e-9) if lim>=0 else -1
                    fail+=w*px*cn[min(len(cn)-1,max(0,k+1))]
    return fail,esc
def check():
    """Same rates from this script and from evals/stats.py, for no drop and a 10-point drop."""
    for d in (0, .1):
        print("tasks", [round(x, 5) for x in two_stage(TASK*2, 3, .95-d, .95, .1, 8, 1, 4.0, 3, 0)], [round(x, 5) for x in s.tasks(.95-d, .95, .1)])
        print("soft ", [round(x, 5) for x in two_stage(SOFT, 3, .9-d, .9, .3, 12, 5, 8.5, 3, 0)], [round(x, 5) for x in s.two_stage(s.SOFT_RULE, SOFT*3, .9-d, .9, .3)])


if __name__ == "__main__":
    check()
