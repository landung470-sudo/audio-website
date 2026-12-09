import os, re, secrets, shutil, hashlib, hmac
from urllib.parse import urlsplit
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, Request, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from pymongo import MongoClient, ASCENDING, DESCENDING
from bson import ObjectId
from passlib.context import CryptContext


SITE_CONTENT_DEFAULTS = {
    "meta.title":"MBH AUDIO — Sound & Event Production", "meta.description":"MBH AUDIO — rental sound system profesional untuk wedding, konser, gathering, seminar, dan berbagai acara.",
    "topline.offer":"SOUND SYSTEM • TATA CAHAYA • PRODUKSI ACARA", "topline.whatsapp":"WhatsApp kami ↗",
    "brand.mark":"M", "brand.short":"MBH", "brand.name":"AUDIO", "brand.tagline":"SOUND SYSTEM & PRODUKSI ACARA",
    "nav.services":"Layanan", "nav.packages":"Paket", "nav.gallery":"Galeri", "nav.about":"Tentang", "nav.faq":"FAQ", "nav.track":"Cek Pemesanan", "nav.booking":"Booking Sekarang ↗",
    "hero.eyebrow":"SUARA YANG MENGHIDUPKAN MOMEN", "hero.title1":"Jadikan Setiap", "hero.title2":"Momen", "hero.title3":"Lebih Berkesan.", "hero.description":"Pengalaman audio dan produksi acara yang dirancang dengan detail. Dari acara kecil hingga panggung berskala besar, kami hadirkan kualitas suara terbaik.", "hero.primary":"Rencanakan Acara ↗", "hero.secondary":"Lihat pengalaman kami", "hero.meta1.title":"AUDIO PROFESIONAL", "hero.meta1.desc":"Peralatan terawat", "hero.meta2.title":"TIM AHLI", "hero.meta2.desc":"Tim berpengalaman", "hero.meta3.title":"TEPAT WAKTU", "hero.meta3.desc":"Tepat waktu & profesional", "hero.stamp1":"EST.", "hero.stamp2":"MBH", "hero.stamp3":"PENGALAMAN ACARA", "hero.scroll":"GULIR UNTUK MELIHAT ↓",
    "trust.1":"Audio system profesional", "trust.2":"Operator & crew berpengalaman", "trust.3":"Paket fleksibel sesuai kebutuhan", "trust.4":"Konsultasi sebelum acara",
    "about.kicker":"TENTANG KAMI — 01", "about.title1":"Kami hadirkan", "about.title2":"pengalaman suara", "about.title3":"terbaik.", "about.lead":"Lebih dari sekadar menyewakan perangkat audio. MBH AUDIO membantu memastikan setiap momen terdengar sempurna.", "about.body":"Kami menyediakan kebutuhan sound system, lighting, dan dukungan teknis untuk wedding, gathering, seminar, konser, launching, hingga acara komunitas. Setiap kebutuhan dibicarakan lebih dulu agar konfigurasi dan anggaran sesuai dengan acara Anda.", "about.cta":"Ceritakan acara Anda ↗",
    "services.kicker":"LAYANAN KAMI — 02", "services.title1":"Produksi acara", "services.title2":"lebih mudah.", "services.intro":"Satu partner untuk kebutuhan teknis acara Anda. Pilih layanan yang dibutuhkan dan konsultasikan detailnya bersama tim kami.",
    "service.1.tag":"01 / AUDIO", "service.1.title":"Sistem Suara", "service.1.desc":"Speaker, subwoofer, mixer, microphone, dan operator sesuai skala acara.", "service.2.tag":"02 / LIGHTING", "service.2.title":"Tata Cahaya Panggung", "service.2.desc":"Lighting panggung untuk membangun suasana dan memperkuat pengalaman visual.", "service.3.tag":"03 / CREW", "service.3.title":"Kru Teknis", "service.3.desc":"Sound engineer dan kru teknis untuk instalasi, pengoperasian, dan standby.", "service.4.tag":"04 / EVENT", "service.4.title":"Dukungan Acara", "service.4.desc":"Dukungan kebutuhan teknis event yang dapat disesuaikan dengan rundown.",
    "packages.popular":"MOST POPULAR", "packages.kicker":"PAKET KAMI — 03", "packages.title1":"Temukan paket", "packages.title2":"yang tepat.", "packages.intro":"Harga paket merupakan harga awal untuk durasi satu hari. Kebutuhan lokasi, transportasi, durasi, dan konfigurasi khusus akan dikonfirmasi oleh admin.",
    "feature.kicker":"SUASANA YANG TEPAT — 04", "feature.title1":"Setiap detail", "feature.title2":"membawa perbedaan.", "feature.desc":"Dari pemilihan perangkat hingga pengecekan akhir, kami memperhatikan detail agar acara berjalan lebih tenang dan berkesan.", "feature.button":"Diskusikan kebutuhan ↗",
    "process.kicker":"CARA PEMESANAN — 05", "process.title1":"Langkah mudah.", "process.title2":"Suara terbaik.", "step.1.title":"Ceritakan acara", "step.1.desc":"Isi tanggal, lokasi, jenis acara, dan kebutuhan Anda.", "step.2.title":"Pilih paket", "step.2.desc":"Tentukan paket awal. Tim kami akan bantu menyesuaikan setup.", "step.3.title":"Konfirmasi & DP", "step.3.desc":"Admin memeriksa ketersediaan dan mengirim instruksi pembayaran resmi.", "step.4.title":"Nikmati acara Anda", "step.4.desc":"Tim menyiapkan perangkat sesuai kesepakatan dan jadwal acara.",
    "booking.kicker":"WUJUDKAN ACARA ANDA — 06", "booking.title1":"Ceritakan", "booking.title2":"acara Anda.", "booking.desc":"Isi detail awal pemesanan. Tim MBH AUDIO akan menghubungi Anda untuk konfirmasi ketersediaan, biaya final, dan ketentuan sewa.", "booking.contactLabel":"INGIN DISKUSI CEPAT?", "booking.contactButton":"Hubungi WhatsApp ↗", "booking.note":"* Booking belum dianggap terkonfirmasi sebelum mendapat persetujuan admin dan pembayaran DP sesuai kesepakatan.", "booking.panel":"Siap merencanakan acara Anda?", "booking.openForm":"Buka Formulir Pemesanan ↗", "booking.formTitle":"FORMULIR PEMESANAN", "booking.formNo":"FORMULIR 01 / 01", "booking.submit":"Kirim permintaan pemesanan ↗", "booking.costLabel":"Perkiraan biaya", "booking.costNote":"Harga final dapat berubah setelah survei/konsultasi lokasi dan kebutuhan teknis.", "booking.privacy":"Data digunakan untuk memproses permintaan pemesanan Anda.",
    "form.name":"Nama lengkap", "form.phone":"Nomor WhatsApp", "form.email":"Email (opsional)", "form.event":"Jenis acara", "form.date":"Tanggal acara", "form.duration":"Durasi (hari)", "form.location":"Lokasi acara", "form.package":"Pilih paket", "form.addons":"Layanan tambahan", "form.payment":"Metode pembayaran", "form.notes":"Catatan kebutuhan", "form.namePlaceholder":"Nama pemesan", "form.phonePlaceholder":"08xxxxxxxxxx", "form.emailPlaceholder":"email@anda.com", "form.eventPlaceholder":"Pilih jenis acara", "form.locationPlaceholder":"Nama gedung / alamat / kota", "form.packagePlaceholder":"Pilih paket sound system", "form.notesPlaceholder":"Contoh: jumlah tamu, indoor/outdoor, kebutuhan mic, lighting...",
    "track.kicker":"STATUS PEMESANAN — 07", "track.title1":"Sudah memesan?", "track.title2":"Lacak di sini.", "track.desc":"Masukkan kode booking untuk melihat status pemesanan dan pembayaran.", "track.placeholder":"Contoh: MBH-1234567890ABCDEF", "track.button":"Cek status ↗",
    "faq.kicker":"INFORMASI — 08", "faq.title1":"Pertanyaan", "faq.title2":"yang sering diajukan.", "faq.1.q":"Apakah harga sudah termasuk transportasi?", "faq.1.a":"Biaya transportasi dan akomodasi (jika diperlukan) dihitung berdasarkan lokasi acara dan akan dikonfirmasi sebelum booking disetujui.", "faq.2.q":"Bagaimana cara mengunci tanggal acara?", "faq.2.a":"Kirim permintaan pemesanan terlebih dahulu. Tanggal baru dianggap terkonfirmasi setelah admin memeriksa ketersediaan, menyepakati biaya, dan menerima DP sesuai instruksi resmi.", "faq.3.q":"Berapa DP yang harus dibayarkan?", "faq.3.a":"Persentase DP awal pada sistem adalah 30% dan dapat diubah admin. Nilai final mengikuti penawaran dan kesepakatan tertulis.", "faq.4.q":"Apakah bisa request paket khusus?", "faq.4.a":"Bisa. Tuliskan kebutuhan pada catatan booking atau hubungi tim melalui WhatsApp untuk konsultasi konfigurasi.", "faq.5.q":"Bagaimana jika ingin membatalkan atau mengubah jadwal?", "faq.5.a":"Ketentuan pembatalan, perubahan jadwal, overtime, kerusakan perangkat, dan pengembalian dana harus disepakati tertulis dengan admin sebelum pembayaran.",
    "footer.tagline1":"Menciptakan momen lebih baik", "footer.tagline2":"melalui suara terbaik.", "footer.button":"Hubungi kami ↗", "footer.copyright":"HAK CIPTA DILINDUNGI.", "footer.closing":"SIAP UNTUK MOMEN BESAR BERIKUTNYA."
}

BASE=Path(__file__).resolve().parent
PUBLIC=BASE/'public'
PRIVATE=BASE/'private'
PRIVATE.mkdir(parents=True, exist_ok=True)
ADMIN_PANEL_FILE=PRIVATE/'admin.html'
# Avoid /app/uploads, which is already occupied in this FastAPI Cloud deployment.
UPLOADS=BASE/'mbh_media_storage'/'uploads'
UPLOADS.mkdir(parents=True, exist_ok=True)
MONGO_URI=os.getenv('MONGODB_URI','')
if not MONGO_URI: raise RuntimeError('MONGODB_URI belum diisi. Atur environment variable di hosting.')
client=MongoClient(MONGO_URI,serverSelectionTimeoutMS=15000)
db=client[os.getenv('MONGODB_DB','mbh_audio')]
pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
app=FastAPI(title='MBH AUDIO API',version='1.1.0')
SESSION_SECRET=os.getenv('SESSION_SECRET','').strip()
if len(SESSION_SECRET) < 32:
    raise RuntimeError('SESSION_SECRET belum aman. Isi Environment Variable SESSION_SECRET dengan nilai acak minimal 32 karakter di FastAPI Cloud.')
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie='mbh_admin_session',
    https_only=os.getenv('COOKIE_SECURE','true').lower() == 'true',
    same_site='lax',
    max_age=4 * 60 * 60,
)

@app.middleware('http')
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
    if request.url.scheme == 'https':
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    if request.url.path.startswith('/admin') or request.url.path.startswith('/api/admin'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
    return response

@app.on_event('startup')
def startup():
    client.admin.command('ping')
    db.admins.create_index('email',unique=True); db.bookings.create_index('code',unique=True)
    db.bookings.create_index([('event_date',ASCENDING),('status',ASCENDING)])
    db.settings.create_index('key',unique=True); db.expenses.create_index('expense_date')
    db.admin_login_limits.create_index('expires_at', expireAfterSeconds=0)
    if db.packages.count_documents({})==0:
        pics=['https://images.unsplash.com/photo-1524368535928-5b5e00ddc76f?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1506157786151-b8491531f063?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1459749411175-04bf5292ceea?auto=format&fit=crop&w=1000&q=85']
        rows=[('Paket Acoustic','Ringkas & jernih','Ideal untuk gathering kecil, ulang tahun, dan acara indoor.',850000,'50–100 orang',['2 speaker aktif','2 microphone wireless','Mixer audio','Operator sound'],pics[0]),('Paket Standard','Pilihan favorit','Suara bertenaga untuk acara keluarga, seminar, dan komunitas.',1750000,'100–250 orang',['4 speaker full-range','2 subwoofer','4 microphone','Mixer digital','Operator'],pics[1]),('Paket Premium','Powerful experience','Setup profesional untuk wedding, konser mini, dan acara perusahaan.',3500000,'250–500 orang',['6 speaker full-range','4 subwoofer','6 microphone','Mixer digital','Lighting basic','Crew teknis'],pics[2]),('Paket Concert','Skala besar','Produksi audio untuk panggung besar dan event outdoor.',6500000,'500–1.000 orang',['Line array system','Subwoofer system','Digital mixer','Wireless microphone','Lighting stage','Sound engineer'],pics[3])]
        db.packages.insert_many([dict(name=n,subtitle=s,description=d,price=p,capacity=c,features=f,image=i,active=True,created_at=datetime.utcnow()) for n,s,d,p,c,f,i in rows])
    if db.add_ons.count_documents({})==0: db.add_ons.insert_many([{'name':n,'price':p,'active':True} for n,p in [('Extra microphone',100000),('Lighting tambahan',350000),('Operator tambahan',250000),('Karaoke set',200000)]])
    if db.inventory.count_documents({})==0: db.inventory.insert_many([{'name':n,'category':'Audio','quantity':q,'condition':'Baik','notes':''} for n,q in [('Speaker aktif',4),('Subwoofer',2),('Microphone wireless',4),('Mixer digital',1)]])
    defaults={'dp_percent':'30','whatsapp_number':os.getenv('WHATSAPP_NUMBER','628315223324'),'qris_image':'','bank_name':'','bank_account':'','bank_holder':'','hero_image':'/assets/hero-stage.png','feature_image':'https://images.unsplash.com/photo-1506157786151-b8491531f063?auto=format&fit=crop&w=1400&q=90'}
    for k,v in defaults.items(): db.settings.update_one({'key':k},{'$setOnInsert':{'key':k,'value':v}},upsert=True)
    db.settings.update_one({'key':'site_content'},{'$setOnInsert':{'key':'site_content','value':SITE_CONTENT_DEFAULTS}},upsert=True)
    email=os.getenv('ADMIN_EMAIL','').strip().lower(); password=os.getenv('ADMIN_PASSWORD','')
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

ADMIN_MUTATING_METHODS={'POST','PUT','PATCH','DELETE'}

def active_session_admin(req: Request):
    session_admin=req.session.get('admin')
    if not isinstance(session_admin,dict) or not session_admin.get('id'):
        return None
    admin_id=oid(session_admin.get('id'))
    if not admin_id:
        req.session.clear()
        return None
    current=db.admins.find_one({'_id':admin_id,'active':{'$ne':False}},{'_id':1,'name':1,'email':1,'role':1})
    if not current:
        req.session.clear()
        return None
    return {'id':str(current['_id']),'name':current.get('name','Admin'),'email':current.get('email',''),'role':current.get('role','admin')}

def require_admin(req: Request):
    admin=active_session_admin(req)
    if not admin:
        raise HTTPException(401,'Sesi admin tidak aktif. Silakan masuk kembali.')
    if req.method.upper() in ADMIN_MUTATING_METHODS:
        expected=str(req.session.get('csrf_token',''))
        supplied=str(req.headers.get('x-csrf-token',''))
        if not expected or not supplied or not hmac.compare_digest(expected,supplied):
            raise HTTPException(403,'Permintaan ditolak karena token keamanan tidak valid. Muat ulang panel admin.')
    return admin

LOGIN_WINDOW=timedelta(minutes=15)
LOGIN_MAX_ATTEMPTS=8

def login_limit_keys(req: Request, email: str):
    remote=req.client.host if req.client else 'unknown'
    ip_key=hashlib.sha256(('ip:'+remote).encode()).hexdigest()
    email_key=hashlib.sha256(('email:'+email).encode()).hexdigest()
    return [ip_key,email_key]

def check_login_limits(keys):
    now=datetime.utcnow()
    for key in keys:
        row=db.admin_login_limits.find_one({'_id':key})
        if row and row.get('window_start') and row['window_start'] > now-LOGIN_WINDOW and int(row.get('attempts',0)) >= LOGIN_MAX_ATTEMPTS:
            raise HTTPException(429,'Terlalu banyak percobaan masuk. Coba lagi sekitar 15 menit.')

def record_login_failure(keys):
    now=datetime.utcnow(); cutoff=now-LOGIN_WINDOW
    for key in keys:
        row=db.admin_login_limits.find_one({'_id':key})
        if row and row.get('window_start') and row['window_start'] > cutoff:
            db.admin_login_limits.update_one({'_id':key},{'$inc':{'attempts':1},'$set':{'expires_at':now+timedelta(hours=1)}})
        else:
            db.admin_login_limits.replace_one({'_id':key},{'_id':key,'attempts':1,'window_start':now,'expires_at':now+timedelta(hours=1)},upsert=True)

def clear_login_failures(keys):
    if keys:
        db.admin_login_limits.delete_many({'_id':{'$in':keys}})

def money(v):
    try:return max(0,round(float(v or 0)))
    except:return 0

def body_dict(b): return b if isinstance(b,dict) else {}

def site_content_value():
    row=db.settings.find_one({'key':'site_content'}) or {}
    stored=row.get('value') if isinstance(row.get('value'),dict) else {}
    return {**SITE_CONTENT_DEFAULTS, **stored}

@app.get('/api/health')
def health():
    client.admin.command('ping'); return {'ok':True,'service':'MBH AUDIO API','database':'MongoDB'}
@app.get('/api/public')
def public_data():
    packages=[clean(x) for x in db.packages.find({'active':True}).sort('price',1)]
    addons=[clean(x) for x in db.add_ons.find({'active':True}).sort('name',1)]
    settings={x['key']:x['value'] for x in db.settings.find({'key':{'$in':['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder','hero_image','feature_image']}})}
    return {'packages':packages,'addOns':addons,'settings':settings,'content':site_content_value()}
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
    dp_amount=int(__import__('math').ceil(subtotal*dp/100)); code='MBH-'+secrets.token_hex(8).upper()
    doc={'code':code,'customer_name':str(b['customer_name']).strip(),'phone':str(b['phone']).strip(),'email':str(b.get('email','')),'event_type':str(b['event_type']),'event_date':str(b['event_date']),'duration':duration,'location':str(b['location']),'package_id':str(pkg['_id']),'package_name':pkg['name'],'add_ons':addons,'notes':str(b.get('notes','')),'subtotal':subtotal,'dp_percent':dp,'dp_amount':dp_amount,'balance':subtotal-dp_amount,'payment_method':b.get('payment_method') if b.get('payment_method') in ['qris','transfer'] else 'qris','payment_proof':'','payment_status':'unpaid','status':'pending','admin_note':'','created_at':datetime.utcnow()}
    db.bookings.insert_one(doc); return public_doc(doc)
@app.get('/api/bookings/{code}')
def get_booking(code:str):
    normalized=code.strip().upper()
    if len(normalized) > 40 or not re.fullmatch(r'MBH-[A-F0-9]{6,32}',normalized):
        raise HTTPException(404,'Kode booking tidak ditemukan.')
    b=db.bookings.find_one({'code':normalized},{'_id':0,'code':1,'package_name':1,'event_date':1,'duration':1,'subtotal':1,'dp_percent':1,'dp_amount':1,'balance':1,'payment_method':1,'payment_status':1,'status':1,'created_at':1})
    if not b: raise HTTPException(404,'Kode booking tidak ditemukan.')
    b['payment_info']={x['key']:x['value'] for x in db.settings.find({'key':{'$in':['qris_image','bank_name','bank_account','bank_holder']}})}
    return b
@app.post('/api/bookings/{code}/proof')
async def upload_proof(code:str,proof:UploadFile=File(...)):
    if proof.content_type not in ['image/jpeg','image/png','image/webp','application/pdf']: raise HTTPException(400,'Unggah JPG, PNG, WEBP, atau PDF maksimal 5 MB.')
    data=await proof.read(5*1024*1024+1)
    if len(data)>5*1024*1024: raise HTTPException(400,'Ukuran file maksimal 5 MB.')
    if not db.bookings.find_one({'code':code.upper()}): raise HTTPException(404,'Kode booking tidak ditemukan.')
    extensions={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp','application/pdf':'.pdf'}
    ext=extensions[proof.content_type]
    valid_signature=(proof.content_type=='image/jpeg' and data.startswith(b'\xff\xd8\xff')) or (proof.content_type=='image/png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (proof.content_type=='image/webp' and len(data)>12 and data[:4]==b'RIFF' and data[8:12]==b'WEBP') or (proof.content_type=='application/pdf' and data.startswith(b'%PDF-'))
    if not valid_signature: raise HTTPException(400,'Isi file tidak sesuai dengan jenis berkas yang diizinkan.')
    name=f'{int(datetime.utcnow().timestamp())}-{secrets.token_hex(8)}{ext}'
    (UPLOADS/name).write_bytes(data); db.bookings.update_one({'code':code.upper()},{'$set':{'payment_proof':f'/uploads/{name}','payment_status':'review'}})
    return {'message':'Bukti pembayaran berhasil dikirim untuk diperiksa admin.'}
@app.get('/api/admin/me')
def admin_me(req:Request):
    admin=active_session_admin(req)
    if not admin:
        return {'admin':None}
    csrf_token=req.session.get('csrf_token')
    if not csrf_token:
        csrf_token=secrets.token_urlsafe(32)
        req.session['csrf_token']=csrf_token
    return {'admin':admin,'csrf_token':csrf_token}

@app.post('/api/admin/login')
async def admin_login(req:Request):
    origin=req.headers.get('origin')
    host=req.headers.get('host','').lower()
    if origin:
        try:
            origin_host=urlsplit(origin).netloc.lower()
        except ValueError:
            origin_host=''
        if not host or origin_host != host:
            raise HTTPException(403,'Asal permintaan tidak dikenali. Buka halaman login dari website MBH AUDIO.')
    try:
        b=body_dict(await req.json())
    except Exception:
        raise HTTPException(400,'Format data masuk tidak valid.')
    email=str(b.get('email','')).strip().lower()
    password=str(b.get('password',''))
    if not email or len(email)>254 or not password or len(password)>1024:
        raise HTTPException(400,'Email dan kata sandi wajib diisi.')
    keys=login_limit_keys(req,email)
    check_login_limits(keys)
    a=db.admins.find_one({'email':email,'active':{'$ne':False}})
    valid=False
    if a and a.get('password_hash'):
        try:
            valid=pwd.verify(password,a['password_hash'])
        except (ValueError, TypeError):
            valid=False
    if not valid:
        record_login_failure(keys)
        raise HTTPException(401,'Email atau kata sandi admin tidak sesuai.')
    clear_login_failures(keys)
    csrf_token=secrets.token_urlsafe(32)
    req.session.clear()
    req.session['admin']={'id':str(a['_id']),'name':a.get('name','Admin'),'email':a['email'],'role':a.get('role','admin')}
    req.session['csrf_token']=csrf_token
    return {'ok':True,'admin':req.session['admin'],'csrf_token':csrf_token}

@app.post('/api/admin/logout')
def logout(req:Request):
    require_admin(req)
    req.session.clear()
    return {'ok':True}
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
        if k in ['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder','hero_image','feature_image']: db.settings.update_one({'key':k},{'$set':{'value':str(v)}},upsert=True)
    return {'ok':True}
@app.get('/api/admin/content')
def get_admin_content(req:Request):
    require_admin(req)
    return site_content_value()

@app.put('/api/admin/content')
async def update_admin_content(req:Request):
    require_admin(req); values=body_dict(await req.json())
    allowed=set(SITE_CONTENT_DEFAULTS)
    updated={}
    for key,value in values.items():
        if key in allowed:
            text_value=str(value if value is not None else '').strip()
            if len(text_value)>2000: raise HTTPException(400,f'Teks {key} terlalu panjang (maksimal 2.000 karakter).')
            updated[key]=text_value
    current=site_content_value(); current.update(updated)
    db.settings.update_one({'key':'site_content'},{'$set':{'value':current}},upsert=True)
    return {'ok':True,'content':current}

@app.get('/api/admin/addons')
def list_addons(req:Request):
    require_admin(req); return [clean(x) for x in db.add_ons.find().sort('name',1)]

@app.post('/api/admin/addons',status_code=201)
async def create_addon(req:Request):
    require_admin(req); b=body_dict(await req.json())
    name=str(b.get('name','')).strip()
    if not name: raise HTTPException(400,'Nama layanan tambahan wajib diisi.')
    d={'name':name,'price':money(b.get('price')),'active':b.get('active') is not False}
    r=db.add_ons.insert_one(d); d['id']=str(r.inserted_id); return d

@app.put('/api/admin/addons/{id}')
async def update_addon(id:str,req:Request):
    require_admin(req); b=body_dict(await req.json()); oidv=oid(id)
    if not oidv: raise HTTPException(400,'ID layanan tambahan tidak valid.')
    d={'name':str(b.get('name','')).strip(),'price':money(b.get('price')),'active':b.get('active') is not False}
    db.add_ons.update_one({'_id':oidv},{'$set':d}); item=db.add_ons.find_one({'_id':oidv})
    if not item: raise HTTPException(404,'Layanan tambahan tidak ditemukan.')
    return clean(item)

@app.delete('/api/admin/addons/{id}')
def remove_addon(id:str,req:Request):
    require_admin(req); oidv=oid(id)
    if not oidv: raise HTTPException(400,'ID layanan tambahan tidak valid.')
    db.add_ons.update_one({'_id':oidv},{'$set':{'active':False}}); return {'ok':True}

@app.get('/api/admin/report')
def report(req:Request):
    require_admin(req); bookings=list(db.bookings.find()); expenses=list(db.expenses.find()); m={}
    for b in bookings:
        dt=b.get('created_at',datetime.utcnow()); month=dt.strftime('%Y-%m') if isinstance(dt,datetime) else str(dt)[:7]; m.setdefault(month,{'month':month,'bookings':0,'revenue':0}); m[month]['bookings']+=1
        if b.get('status') in ['confirmed','completed']:m[month]['revenue']+=b.get('subtotal',0)
    return {'monthly':sorted(m.values(),key=lambda x:x['month'],reverse=True)[:12],'expenses':sum(x.get('amount',0) for x in expenses)}

@app.get('/admin')
@app.get('/admin/')
@app.get('/admin/login')
def admin_login_page(req:Request):
    if active_session_admin(req):
        return RedirectResponse('/admin/panel',status_code=303)
    return FileResponse(PUBLIC/'admin-login.html',headers={'Cache-Control':'no-store'})

@app.get('/admin/panel')
@app.get('/admin/panel/')
def admin_panel_page(req:Request):
    if not active_session_admin(req):
        return RedirectResponse('/admin',status_code=303)
    return FileResponse(ADMIN_PANEL_FILE,headers={'Cache-Control':'no-store'})

app.mount('/uploads',StaticFiles(directory=str(UPLOADS)),name='uploads')
app.mount('/',StaticFiles(directory=str(PUBLIC),html=True),name='frontend')
