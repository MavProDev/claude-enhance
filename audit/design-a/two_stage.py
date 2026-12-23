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
    f,_=two_stage(TASK*2,3,.95,.95,.1,5,4,0,3,0); print('one-stage check',round(f,5),round(s.gb_fail_probability(.95,.95,.1),5))
    f,_=two_stage(SOFT,3,.9,.9,.3,11,10,0,3,0); print('soft check',round(f,5),round(s.soft_fail_probability(SOFT*3,.9,.9,10,.3),5))
if __name__=='__main__': check()
