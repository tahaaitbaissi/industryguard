import os, json, time, random
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch, torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
CFG=dict(seed=42,val_size=0.20,batch_size=64,num_threads=min(8,os.cpu_count() or 4),data_dir=Path("data"),out_dir=Path("outputs"))
DEVICE=torch.device("cpu"); torch.set_num_threads(CFG["num_threads"])
def set_seed(s): random.seed(s); np.random.seed(s); torch.manual_seed(s)
def read_ucr_tsv(path):
    arr=pd.read_csv(path,sep="\t",header=None).to_numpy(dtype=np.float32); return arr[:,1:],arr[:,0].astype(int)
Xf,yr=read_ucr_tsv(CFG["data_dir"]/"FordA_TRAIN.tsv"); yf=(yr==1).astype(int)
z=np.load(CFG["out_dir"]/"split_indices.npz"); tr,va=z["train"],z["val"]
X_tr,y_tr,zV,y_va=Xf[tr],yf[tr],Xf[va],yf[va]
class Chomp1d(nn.Module):
    def __init__(self,c): super().__init__(); self.c=c
    def forward(self,x): return x[:,:,:-self.c].contiguous() if self.c>0 else x
class TBlock(nn.Module):
    def __init__(self,i,o,k,d,dr):
        super().__init__(); p=(k-1)*d
        try: wn=nn.utils.parametrizations.weight_norm
        except Exception: wn=nn.utils.weight_norm
        self.c1=wn(nn.Conv1d(i,o,k,padding=p,dilation=d)); self.h1,self.a1,self.d1=Chomp1d(p),nn.ReLU(),nn.Dropout(dr)
        self.c2=wn(nn.Conv1d(o,o,k,padding=p,dilation=d)); self.h2,self.a2,self.d2=Chomp1d(p),nn.ReLU(),nn.Dropout(dr)
        self.down=nn.Conv1d(i,o,1) if i!=o else nn.Identity(); self.a=nn.ReLU()
    def forward(self,x):
        o=self.d1(self.a1(self.h1(self.c1(x)))); o=self.d2(self.a2(self.h2(self.c2(o)))); return self.a(o+self.down(x))
class TCN(nn.Module):
    def __init__(self,n_levels=7,n_channels=32,kernel_size=3,dropout=0.1,pooling="last"):
        super().__init__(); B,i=[],1
        for lv in range(n_levels): B.append(TBlock(i,n_channels,kernel_size,d=2**lv,dr=dropout)); i=n_channels
        self.net=nn.Sequential(*B); self.pool=pooling; self.head=nn.Linear(n_channels,1)
    def forward(self,x):
        h=self.net(x); h=h[:,:,-1] if self.pool=="last" else h.mean(dim=-1); return self.head(h).squeeze(-1)
BT=dict(n_channels=32,lr=1e-3,pooling="last",n_levels=7,kernel_size=3,dropout=0.3)
def loader(X,y,bs,sh,se=None):
    ds=TensorDataset(torch.from_numpy(np.ascontiguousarray(X[:,None,:])).float(),torch.from_numpy(np.asarray(y)).float())
    g=None
    if sh: g=torch.Generator(); g.manual_seed(int(se or 0))
    return DataLoader(ds,batch_size=bs,shuffle=sh,generator=g)
@torch.no_grad()
def ev(m,l,c):
    m.eval(); t,co,n=0.0,0,0
    for xb,yb in l:
        xb,yb=xb.to(DEVICE),yb.to(DEVICE); lo=m(xb); t+=c(lo,yb).item()*len(yb); co+=((lo>0).float()==yb).sum().item(); n+=len(yb)
    return t/n,co/n
def train(params,seed=0,max_epochs=100,patience=12):
    set_seed(seed); m=TCN(**{k:params[k] for k in ["n_levels","n_channels","kernel_size","dropout","pooling"]}).to(DEVICE)
    opt=torch.optim.Adam(m.parameters(),lr=params.get("lr",1e-3)); sch=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode="min",factor=0.5,patience=max(2,patience//3)); crit=nn.BCEWithLogitsLoss()
    tl=loader(X_tr,y_tr,CFG["batch_size"],True,seed); vl=loader(zV,y_va,256,False)
    hs=dict(train_loss=[],val_loss=[],train_acc=[],val_acc=[]); best=float("inf"); bs=None; be=0; bad=0; t0=time.perf_counter()
    for ep in range(max_epochs):
        m.train(); tot,co,n=0.0,0,0
        for xb,yb in tl:
            xb,yb=xb.to(DEVICE),yb.to(DEVICE); opt.zero_grad(); lo=m(xb); ls=crit(lo,yb); ls.backward(); opt.step()
            tot+=ls.item()*len(yb); co+=((lo>0).float()==yb).sum().item(); n+=len(yb)
        vll,va=ev(m,vl,crit); hs["train_loss"].append(tot/n); hs["train_acc"].append(co/n); hs["val_loss"].append(vll); hs["val_acc"].append(va); sch.step(vll)
        print(f"[TCN] ep {ep+1} tr {tot/n:.4f}/{co/n:.3f} va {vll:.4f}/{va:.3f}",flush=True)
        if vll<best-1e-4: best,be,bad=vll,ep,0; bs={k:v.detach().clone() for k,v in m.state_dict().items()}
        else:
            bad+=1
            if bad>=patience: break
    m.load_state_dict(bs)
    hs["best_epoch"]=be+1; hs["time_s"]=time.perf_counter()-t0
    json.dump({k:(v if not isinstance(v,list) else [float(x) for x in v]) for k,v in hs.items()},open(CFG["out_dir"]/"hist_TCN_seed0.json","w"))
    print(f"[TCN] done epochs {ep+1} best {be+1}",flush=True)
    return hs
ht=train(BT)
hc=json.load(open(CFG["out_dir"]/"hist_CNN1D_seed0.json"))
fig,axes=plt.subplots(2,2,figsize=(12,7),squeeze=False)
for j,(nm,h) in enumerate([("CNN1D",hc),("TCN",ht)]):
    ep=np.arange(1,len(h["train_loss"])+1)
    axes[0,j].plot(ep,h["train_loss"],label="train"); axes[0,j].plot(ep,h["val_loss"],label="validation")
    axes[0,j].set_title(f"{nm} — loss"); axes[0,j].set_xlabel("epoch"); axes[0,j].legend()
    axes[1,j].plot(ep,h["train_acc"],label="train"); axes[1,j].plot(ep,h["val_acc"],label="validation")
    axes[1,j].set_title(f"{nm} — accuracy"); axes[1,j].set_xlabel("epoch"); axes[1,j].legend()
fig.tight_layout(); fig.savefig(CFG["out_dir"]/"figs"/"learning_curves_nn.png",dpi=150,bbox_inches="tight")
print("learning_curves_nn OK",flush=True)
