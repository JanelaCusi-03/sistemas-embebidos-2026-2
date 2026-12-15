import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import csv, json

OUT = Path(__file__).resolve().parent.parent / 'outputs'
OUT.mkdir(exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)
np.random.seed(SEED)

# 2,000 muestras de entrenamiento uniformes en [-pi, pi]
x_train = rng.uniform(-np.pi, np.pi, 2000).astype(np.float32).reshape(-1,1)
y_train = np.sin(x_train).astype(np.float32)
x_val = np.linspace(-np.pi, np.pi, 401, dtype=np.float32).reshape(-1,1)
y_val = np.sin(x_val)

# Red neuronal densa: 1 -> 16(tanh) -> 16(tanh) -> 1(lineal)
def init(fan_in, fan_out):
    return (rng.standard_normal((fan_in, fan_out)) * np.sqrt(2.0/(fan_in+fan_out))).astype(np.float32)
params = {'W1':init(1,16), 'b1':np.zeros((1,16),np.float32), 'W2':init(16,16), 'b2':np.zeros((1,16),np.float32), 'W3':init(16,1), 'b3':np.zeros((1,1),np.float32)}
m = {k:np.zeros_like(v) for k,v in params.items()}; v={k:np.zeros_like(q) for k,q in params.items()}
beta1,beta2,eps,lr = 0.9,0.999,1e-8,0.01
losses=[]
for epoch in range(1,3001):
    # Forward pass, batches sampled without replacement
    ix = rng.permutation(len(x_train))
    for start in range(0,len(ix),128):
        ids=ix[start:start+128]; X=x_train[ids]; Y=y_train[ids]
        z1=X@params['W1']+params['b1']; a1=np.tanh(z1)
        z2=a1@params['W2']+params['b2']; a2=np.tanh(z2)
        pred=a2@params['W3']+params['b3']
        n=len(X); dz3=(2.0/n)*(pred-Y)
        grads={}
        grads['W3']=a2.T@dz3; grads['b3']=dz3.sum(axis=0,keepdims=True)
        da2=dz3@params['W3'].T; dz2=da2*(1-a2*a2)
        grads['W2']=a1.T@dz2; grads['b2']=dz2.sum(axis=0,keepdims=True)
        da1=dz2@params['W2'].T; dz1=da1*(1-a1*a1)
        grads['W1']=X.T@dz1; grads['b1']=dz1.sum(axis=0,keepdims=True)
        step=(epoch-1)*(int(np.ceil(len(x_train)/128)))+start//128+1
        for k in params:
            m[k]=beta1*m[k]+(1-beta1)*grads[k]
            v[k]=beta2*v[k]+(1-beta2)*(grads[k]**2)
            mh=m[k]/(1-beta1**step); vh=v[k]/(1-beta2**step)
            params[k]-=lr*mh/(np.sqrt(vh)+eps)
    if epoch % 100 == 0:
        a1=np.tanh(x_train@params['W1']+params['b1'])
        a2=np.tanh(a1@params['W2']+params['b2'])
        p=a2@params['W3']+params['b3']
        losses.append((epoch,float(np.mean((p-y_train)**2))))

def predict(X):
    a1=np.tanh(X@params['W1']+params['b1'])
    a2=np.tanh(a1@params['W2']+params['b2'])
    return a2@params['W3']+params['b3']
yp=predict(x_val)
err=yp-y_val
mae=float(np.mean(np.abs(err))); mse=float(np.mean(err**2)); rmse=float(np.sqrt(mse)); maxe=float(np.max(np.abs(err)))
metrics={'seed':SEED,'train_samples':len(x_train),'validation_samples':len(x_val),'epochs':3000,'architecture':'1-16-16-1, tanh/tanh/linear','optimizer':'Adam, learning_rate=0.01, batch_size=128','mae':mae,'mse':mse,'rmse':rmse,'max_absolute_error_validation_grid':maxe,'training_loss_every_100_epochs':losses}
(OUT/'resultados_seno.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'predicciones_seno.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['x_rad','seno_real','prediccion_red','error_absoluto'])
    for x,y,p in zip(x_val[:,0],y_val[:,0],yp[:,0]): w.writerow([f'{x:.6f}',f'{y:.6f}',f'{p:.6f}',f'{abs(p-y):.6f}'])

# Crear gráfico PNG con Pillow (sin inventar capturas de Colab)
W,H=1400,760; im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
try:
    font=ImageFont.truetype('arial.ttf',25); small=ImageFont.truetype('arial.ttf',18); title=ImageFont.truetype('arial.ttf',32)
except OSError:
    font=small=title=ImageFont.load_default()
L,R,T,B=100,40,95,100; pw=W-L-R; ph=H-T-B
def px(x): return L+(x+np.pi)/(2*np.pi)*pw
def py(y): return T+(1.15-y)/2.3*ph
for y in [-1,-.5,0,.5,1]:
    yy=py(y); d.line((L,yy,W-R,yy),fill='#dddddd',width=2); d.text((30,yy-10),f'{y:g}',font=small,fill='#444444')
for x,label in [(-np.pi,'-π'),(-np.pi/2,'-π/2'),(0,'0'),(np.pi/2,'π/2'),(np.pi,'π')]:
    xx=px(x); d.line((xx,T,xx,H-B),fill='#eeeeee',width=1); d.text((xx-18,H-B+18),label,font=small,fill='#444444')
d.rectangle((L,T,W-R,H-B),outline='#444444',width=2)
pts_real=[(px(float(x)),py(float(y))) for x,y in zip(x_val[:,0],y_val[:,0])]
pts_pred=[(px(float(x)),py(float(y))) for x,y in zip(x_val[:,0],yp[:,0])]
d.line(pts_real,fill='#1769aa',width=5); d.line(pts_pred,fill='#e87516',width=4)
d.text((L,T-58),'Aproximación de la función seno con una red neuronal',font=title,fill='#111111')
d.line((W-440,48,W-380,48),fill='#1769aa',width=5); d.text((W-370,34),'seno real',font=small,fill='#222222')
d.line((W-220,48,W-165,48),fill='#e87516',width=4); d.text((W-155,34),'predicción',font=small,fill='#222222')
d.text((L,H-48),f'Validación en {len(x_val)} puntos | MAE={mae:.5f} | RMSE={rmse:.5f} | simulación en Python',font=small,fill='#333333')
im.save(OUT/'grafica_seno.png')

# Persist trained weights in JSON so the experiment can be inspected/reused
(OUT/'pesos_modelo_seno.json').write_text(json.dumps({k:v.tolist() for k,v in params.items()},indent=2),encoding='utf-8')
print(json.dumps({k:metrics[k] for k in ['train_samples','validation_samples','epochs','architecture','mae','mse','rmse','max_absolute_error_validation_grid']},indent=2))

