from explore_dev import *
def candidates():
 for m,delta,age,ca,zo,ke,u,v,diff,edge,lift in objs:
    delay=v+delta*np.minimum(1,v/480)
    w=np.exp(-abs(delta)/140-age/30)*np.where(ca,1,.02)*np.where(zo,1,.06)*np.where(ke,4,1)*np.where(v>1560,.1,1)*lift
    if 780<m<1200:w*=np.where(diff,.1+.2*max(0,1-edge/60),1.)
    idx=np.argsort(delay,kind='stable')
    def quant(w,delay=delay,idx=idx,p=.5,middle=0):
     c=np.cumsum(w[idx]);return np.maximum(0,np.interp(p*c[-1],c-middle*w[idx],delay[idx]))
    base=quant(w)
    r={'base':base}
    for w0 in [.1,.2,.3]:
     r['smooth'+str(w0)]=np.mean(quant(w,p=np.linspace(.5-w0,.5+w0,15)))
    for w0 in [.25,.5,1.]:
     r['center'+str(w0)]=quant(w,middle=w0)
    for rad in [60,150,300,500]:
     r['huber'+str(rad)]=np.average(delay,weights=w/np.maximum(1,np.abs(delay-base)/rad))
     r['snap'+str(rad)]=np.average(delay,weights=w*np.exp(-abs(delay-base)/rad))
     p=base+m
     t2=v+u
     t2=t2+np.round((p-t2)/1440)*1440
     r['slot'+str(rad)]=max(0,np.average(t2,weights=w*np.exp(-abs(t2-p)/rad))-m)
    for fac in [.03,.25,2,8]:
     r['mix'+str(fac)]=quant(w*np.where(zo&ca,1,fac))
     r['pre'+str(fac)]=quant(w*np.where(zo&ca | (u<1020) | (m>=1020),1,fac))
     r['speed'+str(fac)]=quant(w*np.where(v<60,fac,1))
     r['day'+str(fac)]=quant(w*np.where((u<1020)==(m<1020),1,fac))
     d2=delay+np.clip(delta,-240,240)*(np.minimum(1,v/480)-1)*.5
     r['phase'+str(fac)]=quant(w*np.where(np.abs(delta)<90,fac,1))
     r['regular'+str(fac)]=quant(w*np.where(np.abs(delta)<20,fac,1))
     r['recent'+str(fac)]=quant(w*np.where(age<8,fac,1))
     r['weekday'+str(fac)]=quant(w*np.where(((age-delta/1440).round()%7==0),fac,1))
    for rad in [60,120,240]:
     # shrink narrow kernel to broader previous pickup at closest historic time
     r['var'+str(rad)]=quant(w*np.exp(abs(delta)/140-abs(delta)/np.where(zo&ca,rad,140)))
     r['sharp'+str(rad)]=quant(w*np.exp(abs(delta)/140-abs(delta)/np.where(zo&ca,140,rad)))
    for hr in [6,8,10]:
     r['floor'+str(hr)]=max(base,60*hr-m)
    yield r
if __name__=='__main__':
 df=pd.DataFrame(candidates())
 for scope,q in [('all',np.ones(len(df),bool)),('am',dev.分钟.values<1020),('pm',dev.分钟.values>=1020)]:
    z=df[q].subtract(dev.y.values[q],axis=0).abs()
    print(scope,z.mean().base)
    print(pd.concat([z.mean(),z.groupby(dev.月.values[q]).mean().T],axis=1).sort_values(0).head(10).round(2))
