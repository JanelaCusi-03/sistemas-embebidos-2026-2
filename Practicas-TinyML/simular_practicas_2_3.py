from pathlib import Path
import json, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
rng=np.random.default_rng(2026)

# Práctica 2: clasificación k-NN con temperaturas sintéticas
n=6000
temps=rng.uniform(5,40,n).astype(np.float32)
labels=np.where(temps<18,0,np.where(temps<28,1,2)).astype(np.int64)
ix=rng.permutation(n); tr,te=ix[:4800],ix[4800:]
Xtr=temps[tr]; ytr=labels[tr]
pred=[]
for t in temps[te]:
    ids=np.argpartition(np.abs(Xtr-t),3)[:3]
    counts=np.bincount(ytr[ids],minlength=3)
    pred.append(int(np.argmax(counts)))
pred=np.asarray(pred)
acc2=float(np.mean(pred==labels[te]))
cm2=np.zeros((3,3),dtype=int)
for a,b in zip(labels[te],pred): cm2[a,b]+=1

# Práctica 3: escenarios visuales sintéticos -> ocupación por carril -> MLP de acciones.
# Cada escena contiene tres bits de ocupación con ruido de medición leve.
def action(bits):
    left,center,right=bits
    if center==0: return 0 # avanzar
    if left==0: return 1 # giro izq.
    if right==0: return 2 # giro der.
    return 3 # detenerse

def make_samples(count):
    imgs=[]; feats=[]; ys=[]
    for _ in range(count):
        bits=rng.integers(0,2,3)
        img=Image.new('L',(96,96),205); d=ImageDraw.Draw(img)
        d.rectangle((12,8,84,94),fill=125)
        for x in (36,60): d.line((x,8,x,94),fill=225,width=2)
        for lane,b in enumerate(bits):
            if b:
                x0=15+lane*24+rng.integers(-2,3); y0=int(rng.integers(25,78))
                w=int(rng.integers(10,17)); h=int(rng.integers(8,18))
                d.rectangle((x0,y0,x0+w,y0+h),fill=int(rng.integers(15,55)))
        # Features: estimated occupied pixel fraction in each lane, with sensor-like noise.
        arr=np.asarray(img,dtype=np.float32)
        vals=[]
        for lane in range(3):
            x0=13+lane*24; roi=arr[15:90,x0:x0+22]
            vals.append(np.clip((175.0-roi.mean())/95.0,0,1))
        feats.append(vals); ys.append(action(bits)); imgs.append(img)
    return np.asarray(feats,dtype=np.float32),np.asarray(ys,dtype=np.int64),imgs

X,y,imgs=make_samples(5000)
ix=rng.permutation(len(y)); tr,te=ix[:4000],ix[4000:]
A=X[tr]; Y=y[tr]; V=X[te]; Yv=y[te]
# MLP 3 -> 12 tanh -> 4 softmax, optimized with Adam.
params={'W1':(rng.standard_normal((3,12))*0.6).astype(np.float32),'b1':np.zeros((1,12),np.float32),'W2':(rng.standard_normal((12,4))*0.6).astype(np.float32),'b2':np.zeros((1,4),np.float32)}
m={k:np.zeros_like(v) for k,v in params.items()}; v={k:np.zeros_like(q) for k,q in params.items()}
b1,b2,eps,lr=0.9,0.999,1e-8,0.025
step=0
for epoch in range(180):
    order=rng.permutation(len(A))
    for s in range(0,len(A),128):
        ids=order[s:s+128]; xx=A[ids]; yy=Y[ids]; n0=len(ids)
        z1=xx@params['W1']+params['b1']; h=np.tanh(z1)
        z2=h@params['W2']+params['b2']; z2-=z2.max(axis=1,keepdims=True)
        probs=np.exp(z2); probs/=probs.sum(axis=1,keepdims=True)
        dz2=probs; dz2[np.arange(n0),yy]-=1; dz2/=n0
        g={'W2':h.T@dz2,'b2':dz2.sum(axis=0,keepdims=True)}
        dz1=(dz2@params['W2'].T)*(1-h*h)
        g['W1']=xx.T@dz1; g['b1']=dz1.sum(axis=0,keepdims=True)
        step+=1
        for k in params:
            m[k]=b1*m[k]+(1-b1)*g[k]; v[k]=b2*v[k]+(1-b2)*(g[k]**2)
            params[k]-=lr*(m[k]/(1-b1**step))/(np.sqrt(v[k]/(1-b2**step))+eps)

def predict(xx):
    h=np.tanh(xx@params['W1']+params['b1']); z=h@params['W2']+params['b2']; return np.argmax(z,axis=1)
p3=predict(V); acc3=float(np.mean(p3==Yv)); cm3=np.zeros((4,4),dtype=int)
for a,b in zip(Yv,p3): cm3[a,b]+=1

# Evidence graphic: these are generated scenes, explicitly labelled as synthetic.
W,H=960,390
mont=Image.new('RGB',(W,H),'white'); dr=ImageDraw.Draw(mont)
try: font=ImageFont.truetype('arial.ttf',22); title=ImageFont.truetype('arial.ttf',26)
except OSError: font=title=ImageFont.load_default()
dr.text((24,18),'Escenas sintéticas para la práctica de visión',font=title,fill='#111111')
classes=['AVANZAR','GIRAR_IZQUIERDA','GIRAR_DERECHA','DETENERSE']
# pick deterministic examples of each output label
chosen=[]
for target in range(4):
    ix0=next(i for i,bits in enumerate([None]*0)) if False else None
    for i in range(len(imgs)):
        # Recreate action match via features approximating occupancy; use the label vector by regenerate label list stored below.
        pass
# Draw four representative bit patterns directly, with unobscured roadway and obstacle blocks.
patterns=[(0,0,0),(1,1,0),(0,1,1),(1,1,1)]
# Correct intended labels for the bit convention above: center free advances; center blocked and left free turns left; both left/center blocked with right free turns right; all blocked stops.
patterns=[(0,0,1),(1,1,0),(1,1,0),(1,1,1)]
# Ensure four distinct action examples in the explicit lane action policy: (L,C,R)
patterns=[(1,0,1),(0,1,1),(1,1,0),(1,1,1)]
for j,bits in enumerate(patterns):
    xoff=22+j*232; yoff=72
    tile=Image.new('RGB',(190,235),'white'); td=ImageDraw.Draw(tile)
    td.rectangle((32,8,158,226),fill='#818181')
    td.line((74,8,74,226),fill='#dddddd',width=3); td.line((116,8,116,226),fill='#dddddd',width=3)
    for lane,blocked in enumerate(bits):
        if blocked:
            cx=45+lane*42; td.rectangle((cx-12,102,cx+12,136),fill='#1b1b1b')
    mont.paste(tile,(xoff,yoff))
    lab=action(bits); dr.text((xoff+10,318),classes[lab],font=font,fill='#222222')
mont.save(OUT/'escenas_sinteticas_obstaculos.png')

res={
 'seed':2026,
 'practice2':{'method':'k-NN, k=3, one feature: temperature_C','n_total':n,'n_train':len(tr),'n_test':len(te),'thresholds_C':{'baja':'T < 18','normal':'18 <= T < 28','alta':'T >= 28'},'accuracy':acc2,'confusion_matrix':cm2.tolist(),'data':'synthetic uniform 5 to 40 C'},
 'practice3':{'method':'MLP 3-12-4, tanh/softmax, Adam','n_total':len(y),'n_train':len(tr),'n_test':len(te),'classes':['AVANZAR','GIRAR_IZQUIERDA','GIRAR_DERECHA','DETENERSE'],'feature':'synthetic camera scene reduced to three lane occupancy fractions','epochs':180,'accuracy':acc3,'confusion_matrix':cm3.tolist(),'data':'procedural synthetic images; not captured by camera'}
}
(OUT/'resultados_simulacion_practicas_2_3.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'resultados_clasificacion_temperatura.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f); w.writerow(['temperatura_C','clase_real','clase_predicha'])
 names=['baja','normal','alta']
 for t,a,b in zip(temps[te],labels[te],pred): w.writerow([f'{float(t):.2f}',names[int(a)],names[int(b)]])
print(json.dumps(res,ensure_ascii=False,indent=2))
