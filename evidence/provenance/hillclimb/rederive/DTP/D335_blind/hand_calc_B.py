# Independent hand recursion for esc_d (no model imports). Rules as read from model/china.py + core.py docstrings/code.
import math
T=36; dt=0.25
k,mean,r,pi,share,P_months,alpha,delta,omega=2.5,1.5,0.7,0.7,0.4,12.0,0.3,8,1
cutfrac=1.0; first=2
lam=mean/math.gamma(1+1/k)
nb=min(600, math.ceil(lam*18**(1/k)/dt)+1)
cum=[(((i+0.5)*dt)/lam)**k for i in range(nb+1)]
q=[1-math.exp(-(cum[i+1]-cum[i])) for i in range(nb)]; q[0]=1-math.exp(-cum[1])
# domestic etch deliveries: a0 = m0*(0.5+0.5*clip(t/10)), m0 = 33*(1-0.1*clip(t/8)); qualified 3 steps later
m0t=[33*(1-0.1*min(t/8,1)) for t in range(T)]
A=[m0t[t]*(0.5+0.5*min(t/10,1)) for t in range(T)]
Aq=[0,0,0]+A[:T-3]
N=[0.0]
for t in range(T-1): N.append(N[-1]+Aq[t])
P=P_months/12/mean
dom=[0.1*min(max((2027+t*dt-2028)/3,0),1) for t in range(T)]
def run(policy, m_path=None, a_path=None):
    inst=[0.0]*nb; S=0.0; bnp=bp=0.0; fh=[]; expo=0.0; ms=[]; as_=[]; down=[]; Ss=[]
    for t in range(T):
        slots=share*N[t]
        fails=[inst[i]*q[i]*expo for i in range(nb)]; f=sum(fails); fh.append(f)
        inst=[inst[i]-fails[i] for i in range(nb)]
        rep=r*(fh[t-omega] if t-omega>=0 else 0.0)
        bnp+=(1-pi)*f; bp+=pi*f
        if policy:
            a=dom[t]*max(0,f-rep); local=rep+a
            m=max(0,bnp-local)+max(0,bp+P*slots-S-max(0,local-bnp))
        else: a,m=a_path[t],m_path[t]
        arr=rep+a+m; unp=min(arr,bnp); fp=min(S,bp); fa=min(arr-unp,bp-fp); left=arr-unp-fa
        S+=left-fp; bnp-=unp; bp-=fp+fa
        inst=[unp+fp+fa]+inst[:-2]+[inst[-2]+inst[-1]]
        can=min(slots,sum(inst)); up=(1-share)*N[t]+can; U=min(N[t],up)
        expo=1.0 if up>0 else 0.0     # util[etch]=1 (etch binds), U_parts/up = 1
        ms.append(m); as_.append(a); down.append(N[t]-U); Ss.append(S)
        inst[0]+=share*Aq[t]
    return ms,as_,down,Ss,fh
m0,a0,d0,S0,f0=run(True)
cut=[cutfrac if t>=first else 0 for t in range(T)]
short=[m0[t]*cut[t] for t in range(T)]
lag=[0]*delta+short[:T-delta]
ms,as_,down,Ss,fh=run(False,[m0[t]-short[t] for t in range(T)],[a0[t]+alpha*lag[t] for t in range(T)])
print("lam",lam,"nb",nb,"q0..5",[round(x,4) for x in q[:6]])
for t in range(0,28):
    print(t, f"N_D={N[t]:8.3f} slots={share*N[t]:7.3f} m0={m0[t]:7.3f} a0={a0[t]:6.3f} | m={ms[t]:6.3f} a={as_[t]:6.3f} f={fh[t]:6.3f} S={Ss[t]:7.3f} down={down[t]:7.3f} share_down={(down[t]/N[t] if N[t] else 0):.5f} base_down={d0[t]:.4f}")
