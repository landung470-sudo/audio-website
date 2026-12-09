import os, re, secrets, shutil
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pymongo import MongoClient, ASCENDING, DESCENDING
from bson import ObjectId
from passlib.context import CryptContext

BASE=Path(__file__).resolve().parent
PUBLIC=BASE/'public'
# Avoid /app/uploads, which is already occupied in this FastAPI Cloud deployment.
UPLOADS=BASE/'mbh_media_storage'/'uploads'
UPLOADS.mkdir(parents=True, exist_ok=True)
MONGO_URI=os.getenv('MONGODB_URI','')
if not MONGO_URI: raise RuntimeError('MONGODB_URI belum diisi. Atur environment variable di hosting.')
client=MongoClient(MONGO_URI,serverSelectionTimeoutMS=15000)
db=client[os.getenv('MONGODB_DB','mbh_audio')]
pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
app=FastAPI(title='MBH AUDIO API',version='1.0.0')
app.add_middleware(SessionMiddleware,secret_key=os.getenv('SESSION_SECRET','change-this-long-random-secret-before-deploy'),https_only=os.getenv('COOKIE_SECURE','true').lower()=='true',same_site='lax',max_age=28800)

@app.on_event('startup')
def startup():
    client.admin.command('ping')
    db.admins.create_index('email',unique=True); db.bookings.create_index('code',unique=True)
    db.bookings.create_index([('event_date',ASCENDING),('status',ASCENDING)])
    db.settings.create_index('key',unique=True); db.expenses.create_index('expense_date')
    if db.packages.count_documents({})==0:
        pics=['https://images.unsplash.com/photo-1524368535928-5b5e00ddc76f?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1506157786151-b8491531f063?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1459749411175-04bf5292ceea?auto=format&fit=crop&w=1000&q=85']
        rows=[('Paket Acoustic','Ringkas & jernih','Ideal untuk gathering kecil, ulang tahun, dan acara indoor.',850000,'50–100 orang',['2 speaker aktif','2 microphone wireless','Mixer audio','Operator sound'],pics[0]),('Paket Standard','Pilihan favorit','Suara bertenaga untuk acara keluarga, seminar, dan komunitas.',1750000,'100–250 orang',['4 speaker full-range','2 subwoofer','4 microphone','Mixer digital','Operator'],pics[1]),('Paket Premium','Powerful experience','Setup profesional untuk wedding, konser mini, dan acara perusahaan.',3500000,'250–500 orang',['6 speaker full-range','4 subwoofer','6 microphone','Mixer digital','Lighting basic','Crew teknis'],pics[2]),('Paket Concert','Skala besar','Produksi audio untuk panggung besar dan event outdoor.',6500000,'500–1.000 orang',['Line array system','Subwoofer system','Digital mixer','Wireless microphone','Lighting stage','Sound engineer'],pics[3])]
        db.packages.insert_many([dict(name=n,subtitle=s,description=d,price=p,capacity=c,features=f,image=i,active=True,created_at=datetime.utcnow()) for n,s,d,p,c,f,i in rows])
    if db.add_ons.count_documents({})==0: db.add_ons.insert_many([{'name':n,'price':p,'active':True} for n,p in [('Extra microphone',100000),('Lighting tambahan',350000),('Operator tambahan',250000),('Karaoke set',200000)]])
    if db.inventory.count_documents({})==0: db.inventory.insert_many([{'name':n,'category':'Audio','quantity':q,'condition':'Baik','notes':''} for n,q in [('Speaker aktif',4),('Subwoofer',2),('Microphone wireless',4),('Mixer digital',1)]])
    defaults={'dp_percent':'30','whatsapp_number':os.getenv('WHATSAPP_NUMBER','628315223324'),'qris_image':'','bank_name':'','bank_account':'','bank_holder':''}
    for k,v in defaults.items(): db.settings.update_one({'key':k},{'$setOnInsert':{'key':k,'value':v}},upsert=True)
    email=os.getenv('ADMIN_EMAIL','').lower(); password=os.getenv('ADMIN_PASSWORD','')
    if email and password and not password.startswith('GANTI_') and not db.admins.find_one({'email':email}): db.admins.insert_one({'name':os.getenv('ADMIN_NAME','Admin'),'email':email,'password_hash':pwd.hash(password),'role':'admin','created_at':datetime.utcnow()})

def oid(value):
    try: return ObjectId(str(value))
    except: return None

def clean(doc):
    if not doc:return doc
    doc=dict(doc); doc['id']=str(doc.pop('_id'))
    return doc

def public_doc(doc):
    if not doc:return doc
    doc=dict(doc); doc.pop('_id',None); return doc

def require_admin(req):
    if not req.session.get('admin'): raise HTTPException(401,'Silakan login admin.')

def money(v):
    try:return max(0,round(float(v or 0)))
    except:return 0

def body_dict(b): return b if isinstance(b,dict) else {}

@app.get('/api/health')
def health():
    client.admin.command('ping'); return {'ok':True,'service':'MBH AUDIO API','database':'MongoDB'}
@app.get('/api/public')
def public_data():
    packages=[clean(x) for x in db.packages.find({'active':True}).sort('price',1)]
    addons=[clean(x) for x in db.add_ons.find({'active':True}).sort('name',1)]
    settings={x['key']:x['value'] for x in db.settings.find({'key':{'$in':['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder']}})}
    return {'packages':packages,'addOns':addons,'settings':settings}
@app.post('/api/bookings',status_code=201)
async def create_booking(req:Request):
    b=body_dict(await req.json()); required=['customer_name','phone','event_type','event_date','location','package_id']
    if any(not str(b.get(k,'')).strip() for k in required): raise HTTPException(400,'Lengkapi data pemesanan terlebih dahulu.')
    try: event_date=date.fromisoformat(str(b['event_date']))
    except: raise HTTPException(400,'Tanggal acara tidak valid.')
    if event_date<date.today(): raise HTTPException(400,'Tanggal acara tidak valid.')
    pid=oid(b['package_id']); pkg=db.packages.find_one({'_id':pid,'active':True}) if pid else None
    if not pkg: raise HTTPException(400,'Paket tidak ditemukan.')
    duration=max(1,min(14,int(b.get('duration') or 1))); ids=[oid(x) for x in b.get('add_ons',[]) if oid(x)]
    addons=[{'id':str(x['_id']),'name':x['name'],'price':x['price']} for x in db.add_ons.find({'_id':{'$in':ids},'active':True})]
    subtotal=money((pkg['price']+sum(x['price'] for x in addons))*duration)
    setting=db.settings.find_one({'key':'dp_percent'}); dp=max(0,min(100,float((setting or {}).get('value',os.getenv('DP_PERCENT','30')))))
    dp_amount=int(__import__('math').ceil(subtotal*dp/100)); code='MBH-'+secrets.token_hex(3).upper()
    doc={'code':code,'customer_name':str(b['customer_name']).strip(),'phone':str(b['phone']).strip(),'email':str(b.get('email','')),'event_type':str(b['event_type']),'event_date':str(b['event_date']),'duration':duration,'location':str(b['location']),'package_id':str(pkg['_id']),'package_name':pkg['name'],'add_ons':addons,'notes':str(b.get('notes','')),'subtotal':subtotal,'dp_percent':dp,'dp_amount':dp_amount,'balance':subtotal-dp_amount,'payment_method':b.get('payment_method') if b.get('payment_method') in ['qris','transfer'] else 'qris','payment_proof':'','payment_status':'unpaid','status':'pending','admin_note':'','created_at':datetime.utcnow()}
    db.bookings.insert_one(doc); return public_doc(doc)
@app.get('/api/bookings/{code}')
def get_booking(code:str):
    b=db.bookings.find_one({'code':code.upper()},{'_id':0})
    if not b: raise HTTPException(404,'Kode booking tidak ditemukan.')
    b['payment_info']={x['key']:x['value'] for x in db.settings.find({'key':{'$in':['qris_image','bank_name','bank_account','bank_holder']}})}; return b
@app.post('/api/bookings/{code}/proof')
async def upload_proof(code:str,proof:UploadFile=File(...)):
    if proof.content_type not in ['image/jpeg','image/png','image/webp','application/pdf']: raise HTTPException(400,'Unggah JPG, PNG, WEBP, atau PDF maksimal 5 MB.')
    data=await proof.read(5*1024*1024+1)
    if len(data)>5*1024*1024: raise HTTPException(400,'Ukuran file maksimal 5 MB.')
    if not db.bookings.find_one({'code':code.upper()}): raise HTTPException(404,'Kode booking tidak ditemukan.')
    ext=Path(proof.filename or '').suffix.lower(); name=f'{int(datetime.utcnow().timestamp())}-{secrets.token_hex(5)}{ext}'
    (UPLOADS/name).write_bytes(data); db.bookings.update_one({'code':code.upper()},{'$set':{'payment_proof':f'/uploads/{name}','payment_status':'review'}})
    return {'message':'Bukti pembayaran berhasil dikirim untuk diperiksa admin.'}
@app.get('/api/admin/me')
def admin_me(req:Request): return {'admin':req.session.get('admin')}
@app.post('/api/admin/login')
async def admin_login(req:Request):
    b=body_dict(await req.json()); email=str(b.get('email','')).lower(); a=db.admins.find_one({'email':email})
    if not a or not pwd.verify(str(b.get('password','')),a['password_hash']): raise HTTPException(401,'Email atau password salah.')
    req.session.clear(); req.session['admin']={'id':str(a['_id']),'name':a['name'],'email':a['email'],'role':a.get('role','admin')}; return {'admin':req.session['admin']}
@app.post('/api/admin/logout')
def logout(req:Request): require_admin(req); req.session.clear(); return {'ok':True}
@app.get('/api/admin/dashboard')
def dashboard(req:Request):
    require_admin(req); bookings=list(db.bookings.find().sort('created_at',-1).limit(100)); expenses=list(db.expenses.find()); inventory=[clean(x) for x in db.inventory.find().sort('name',1)]
    return {'stats':{'total':len(bookings),'pending':sum(x.get('status')=='pending' for x in bookings),'confirmed':sum(x.get('status')=='confirmed' for x in bookings),'revenue':sum(x.get('subtotal',0) for x in bookings if x.get('status') in ['confirmed','completed'])},'bookings':[clean(x) for x in bookings],'expenses':sum(x.get('amount',0) for x in expenses),'inventory':inventory}
@app.patch('/api/admin/bookings/{id}')
async def update_booking(id:str,req:Request):
    require_admin(req); b=body_dict(await req.json()); update={k:b[k] for k in ['status','payment_status','admin_note'] if k in b}
    if 'status' in update and update['status'] not in ['pending','confirmed','completed','cancelled']: update.pop('status')
    if 'payment_status' in update and update['payment_status'] not in ['unpaid','review','dp_paid','paid','rejected']: update.pop('payment_status')
    oidv=oid(id)
    if not oidv or not update: raise HTTPException(400,'Tidak ada perubahan valid.')
    db.bookings.update_one({'_id':oidv},{'$set':update}); doc=db.bookings.find_one({'_id':oidv})
    if not doc: raise HTTPException(404,'Booking tidak ditemukan.')
    return clean(doc)
@app.get('/api/admin/packages')
def packages(req:Request): require_admin(req); return [clean(x) for x in db.packages.find().sort('created_at',1)]
@app.post('/api/admin/packages',status_code=201)
async def add_package(req:Request):
    require_admin(req); b=body_dict(await req.json()); d={'name':str(b.get('name','Paket baru')),'subtitle':b.get('subtitle',''),'description':b.get('description',''),'price':money(b.get('price')),'capacity':b.get('capacity',''),'features':b.get('features',[]) if isinstance(b.get('features',[]),list) else [],'image':b.get('image',''),'active':b.get('active') is not False,'created_at':datetime.utcnow()}; r=db.packages.insert_one(d); d['id']=str(r.inserted_id); return d
@app.put('/api/admin/packages/{id}')
async def edit_package(id:str,req:Request):
    require_admin(req); b=body_dict(await req.json()); oidv=oid(id)
    if not oidv: raise HTTPException(400,'ID paket tidak valid.')
    d={k:b.get(k,default) for k,default in [('name','Paket'),('subtitle',''),('description',''),('capacity',''),('image','')]}; d.update(price=money(b.get('price')),features=b.get('features',[]) if isinstance(b.get('features',[]),list) else [],active=b.get('active') is not False)
    db.packages.update_one({'_id':oidv},{'$set':d}); x=db.packages.find_one({'_id':oidv})
    if not x: raise HTTPException(404,'Paket tidak ditemukan.')
    return clean(x)
@app.delete('/api/admin/packages/{id}')
def delete_package(id:str,req:Request): require_admin(req); oidv=oid(id); db.packages.update_one({'_id':oidv},{'$set':{'active':False}}) if oidv else None; return {'ok':True}
@app.get('/api/admin/inventory')
def inventory(req:Request): require_admin(req); return [clean(x) for x in db.inventory.find().sort('name',1)]
@app.post('/api/admin/inventory',status_code=201)
async def add_inventory(req:Request):
    require_admin(req); b=body_dict(await req.json()); d={'name':b.get('name'),'category':b.get('category','Audio'),'quantity':max(0,int(b.get('quantity',0))),'condition':b.get('condition','Baik'),'notes':b.get('notes',''),'updated_at':datetime.utcnow()}; r=db.inventory.insert_one(d); d['id']=str(r.inserted_id); return d
@app.put('/api/admin/inventory/{id}')
async def edit_inventory(id:str,req:Request):
    require_admin(req); b=body_dict(await req.json()); oidv=oid(id); d={'name':b.get('name'),'category':b.get('category','Audio'),'quantity':max(0,int(b.get('quantity',0))),'condition':b.get('condition','Baik'),'notes':b.get('notes',''),'updated_at':datetime.utcnow()}; db.inventory.update_one({'_id':oidv},{'$set':d}) if oidv else None; x=db.inventory.find_one({'_id':oidv}) if oidv else None
    if not x: raise HTTPException(404,'Inventaris tidak ditemukan.')
    return clean(x)
@app.delete('/api/admin/inventory/{id}')
def delete_inventory(id:str,req:Request): require_admin(req); oidv=oid(id); db.inventory.delete_one({'_id':oidv}) if oidv else None; return {'ok':True}
@app.get('/api/admin/expenses')
def expenses(req:Request): require_admin(req); return [clean(x) for x in db.expenses.find().sort([('expense_date',-1),('created_at',-1)])]
@app.post('/api/admin/expenses',status_code=201)
async def add_expense(req:Request):
    require_admin(req); b=body_dict(await req.json()); d={'title':b.get('title'),'amount':money(b.get('amount')),'expense_date':b.get('expense_date',date.today().isoformat()),'category':b.get('category','Operasional'),'notes':b.get('notes',''),'created_at':datetime.utcnow()}; r=db.expenses.insert_one(d); d['id']=str(r.inserted_id); return d
@app.delete('/api/admin/expenses/{id}')
def delete_expense(id:str,req:Request): require_admin(req); oidv=oid(id); db.expenses.delete_one({'_id':oidv}) if oidv else None; return {'ok':True}
@app.get('/api/admin/settings')
def settings(req:Request): require_admin(req); return {x['key']:x['value'] for x in db.settings.find()}
@app.put('/api/admin/settings')
async def save_settings(req:Request):
    require_admin(req); b=body_dict(await req.json())
    for k,v in b.items():
        if k in ['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder']: db.settings.update_one({'key':k},{'$set':{'value':str(v)}},upsert=True)
    return {'ok':True}
@app.get('/api/admin/report')
def report(req:Request):
    require_admin(req); bookings=list(db.bookings.find()); expenses=list(db.expenses.find()); m={}
    for b in bookings:
        dt=b.get('created_at',datetime.utcnow()); month=dt.strftime('%Y-%m') if isinstance(dt,datetime) else str(dt)[:7]; m.setdefault(month,{'month':month,'bookings':0,'revenue':0}); m[month]['bookings']+=1
        if b.get('status') in ['confirmed','completed']:m[month]['revenue']+=b.get('subtotal',0)
    return {'monthly':sorted(m.values(),key=lambda x:x['month'],reverse=True)[:12],'expenses':sum(x.get('amount',0) for x in expenses)}

app.mount('/uploads',StaticFiles(directory=str(UPLOADS)),name='uploads')
app.mount('/',StaticFiles(directory=str(PUBLIC),html=True),name='frontend')
