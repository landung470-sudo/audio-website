require('dotenv').config();
const express=require('express');
const session=require('express-session');
const MongoStore=require('connect-mongo');
const {MongoClient,ObjectId}=require('mongodb');
const bcrypt=require('bcryptjs');
const helmet=require('helmet');
const rateLimit=require('express-rate-limit');
const multer=require('multer');
const path=require('path');
const fs=require('fs');
const crypto=require('crypto');

const app=express();
const PORT=process.env.PORT||3000;
const uploadDir=path.join(__dirname,'uploads');
fs.mkdirSync(uploadDir,{recursive:true});
app.set('trust proxy',1);
app.use(helmet({contentSecurityPolicy:false}));
app.use(express.json({limit:'1mb'}));
app.use(express.urlencoded({extended:true}));
app.use('/uploads',express.static(uploadDir,{maxAge:'1d'}));
app.use(express.static(path.join(__dirname,'public')));
const limiter=rateLimit({windowMs:15*60*1000,limit:100,standardHeaders:'draft-7',legacyHeaders:false});
app.use('/api/',limiter);
const storage=multer.diskStorage({destination:uploadDir,filename:(_,file,cb)=>cb(null,`${Date.now()}-${crypto.randomBytes(5).toString('hex')}${path.extname(file.originalname).toLowerCase()}`)});
const proofUpload=multer({storage,limits:{fileSize:5*1024*1024},fileFilter:(_,file,cb)=>cb(null,['image/jpeg','image/png','image/webp','application/pdf'].includes(file.mimetype))});
let client,db;
const col=name=>db.collection(name);
const oid=id=>ObjectId.isValid(String(id))?new ObjectId(String(id)):null;
const clean=doc=>{if(!doc)return doc;const {_id,...rest}=doc;return {...rest,id:String(_id)}};
const money=n=>Math.max(0,Math.round(Number(n)||0));
const auth=(req,res,next)=>req.session.admin?next():res.status(401).json({error:'Silakan login admin.'});
const asyncRoute=fn=>(req,res,next)=>Promise.resolve(fn(req,res,next)).catch(next);
const settingsDefaults=[['dp_percent','30'],['whatsapp_number',process.env.WHATSAPP_NUMBER||'628315223324'],['qris_image',''],['bank_name',''],['bank_account',''],['bank_holder','']];

async function bootstrap(){
 const uri=process.env.MONGODB_URI;
 if(!uri)throw new Error('MONGODB_URI belum diisi. Buat database MongoDB Atlas lalu isi .env.');
 client=new MongoClient(uri,{serverSelectionTimeoutMS:15000});await client.connect();
 db=client.db(process.env.MONGODB_DB||'mbh_audio');
 await Promise.all([
  col('admins').createIndex({email:1},{unique:true}),col('bookings').createIndex({code:1},{unique:true}),
  col('bookings').createIndex({event_date:1,status:1}),col('packages').createIndex({active:1,price:1}),
  col('settings').createIndex({key:1},{unique:true}),col('expenses').createIndex({expense_date:-1})
 ]);
 if(await col('packages').countDocuments()===0){
  const pics=['https://images.unsplash.com/photo-1524368535928-5b5e00ddc76f?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1506157786151-b8491531f063?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1000&q=85','https://images.unsplash.com/photo-1459749411175-04bf5292ceea?auto=format&fit=crop&w=1000&q=85'];
  const seeds=[['Paket Acoustic','Ringkas & jernih','Ideal untuk gathering kecil, ulang tahun, dan acara indoor.',850000,'50–100 orang',['2 speaker aktif','2 microphone wireless','Mixer audio','Operator sound'],pics[0]],['Paket Standard','Pilihan favorit','Suara bertenaga untuk acara keluarga, seminar, dan komunitas.',1750000,'100–250 orang',['4 speaker full-range','2 subwoofer','4 microphone','Mixer digital','Operator'],pics[1]],['Paket Premium','Powerful experience','Setup profesional untuk wedding, konser mini, dan acara perusahaan.',3500000,'250–500 orang',['6 speaker full-range','4 subwoofer','6 microphone','Mixer digital','Lighting basic','Crew teknis'],pics[2]],['Paket Concert','Skala besar','Produksi audio untuk panggung besar dan event outdoor.',6500000,'500–1.000 orang',['Line array system','Subwoofer system','Digital mixer','Wireless microphone','Lighting stage','Sound engineer'],pics[3]]];
  await col('packages').insertMany(seeds.map(([name,subtitle,description,price,capacity,features,image])=>({name,subtitle,description,price,capacity,features,image,active:true,created_at:new Date()})));
 }
 if(await col('add_ons').countDocuments()===0)await col('add_ons').insertMany([['Extra microphone',100000],['Lighting tambahan',350000],['Operator tambahan',250000],['Karaoke set',200000]].map(([name,price])=>({name,price,active:true})));
 if(await col('inventory').countDocuments()===0)await col('inventory').insertMany([{name:'Speaker aktif',category:'Audio',quantity:4,condition:'Baik',notes:''},{name:'Subwoofer',category:'Audio',quantity:2,condition:'Baik',notes:''},{name:'Microphone wireless',category:'Audio',quantity:4,condition:'Baik',notes:''},{name:'Mixer digital',category:'Audio',quantity:1,condition:'Baik',notes:''}]);
 for(const [key,value] of settingsDefaults)await col('settings').updateOne({key},{$setOnInsert:{key,value}},{upsert:true});
 if(process.env.ADMIN_EMAIL&&process.env.ADMIN_PASSWORD&&!process.env.ADMIN_PASSWORD.startsWith('GANTI_')){const email=process.env.ADMIN_EMAIL.toLowerCase();if(!await col('admins').findOne({email})){const password_hash=await bcrypt.hash(process.env.ADMIN_PASSWORD,12);await col('admins').insertOne({name:process.env.ADMIN_NAME||'Admin',email,password_hash,role:'admin',created_at:new Date()})}}
 app.use(session({secret:process.env.SESSION_SECRET||'development-only-change-this-secret',resave:false,saveUninitialized:false,store:MongoStore.create({client,dbName:db.databaseName,collectionName:'sessions',ttl:8*60*60}),cookie:{httpOnly:true,secure:process.env.NODE_ENV==='production',sameSite:'lax',maxAge:8*60*60*1000}}));
}

app.get('/api/health',(req,res)=>res.json({ok:true,service:'MBH AUDIO API',database:'MongoDB'}));
app.get('/api/public',asyncRoute(async(req,res)=>{const [packages,addOns,settings]=await Promise.all([col('packages').find({active:true}).sort({price:1}).toArray(),col('add_ons').find({active:true}).sort({name:1}).toArray(),col('settings').find({key:{$in:['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder']}}).toArray()]);res.json({packages:packages.map(clean),addOns:addOns.map(clean),settings:Object.fromEntries(settings.map(x=>[x.key,x.value]))})}));
app.post('/api/bookings',asyncRoute(async(req,res)=>{const b=req.body;const required=['customer_name','phone','event_type','event_date','location','package_id'];if(required.some(k=>!String(b[k]||'').trim()))return res.status(400).json({error:'Lengkapi data pemesanan terlebih dahulu.'});const date=new Date(`${b.event_date}T00:00:00`);if(Number.isNaN(date.getTime())||date<new Date(new Date().toDateString()))return res.status(400).json({error:'Tanggal acara tidak valid.'});const packageId=oid(b.package_id);const pkg=packageId?await col('packages').findOne({_id:packageId,active:true}):null;if(!pkg)return res.status(400).json({error:'Paket tidak ditemukan.'});const duration=Math.max(1,Math.min(14,Number(b.duration)||1));const ids=Array.isArray(b.add_ons)?b.add_ons.map(oid).filter(Boolean):[];const addons=ids.length?(await col('add_ons').find({_id:{$in:ids},active:true}).toArray()).map(x=>({id:String(x._id),name:x.name,price:x.price})):[];const subtotal=money((Number(pkg.price)+addons.reduce((s,x)=>s+Number(x.price),0))*duration);const dpSetting=await col('settings').findOne({key:'dp_percent'});const dpPercent=Math.max(0,Math.min(100,Number(dpSetting?.value||process.env.DP_PERCENT||30)));const dpAmount=Math.ceil(subtotal*dpPercent/100);const code='MBH-'+crypto.randomBytes(3).toString('hex').toUpperCase();const doc={code,customer_name:String(b.customer_name).trim(),phone:String(b.phone).trim(),email:String(b.email||''),event_type:String(b.event_type),event_date:b.event_date,duration,location:String(b.location),package_id:String(pkg._id),package_name:pkg.name,add_ons:addons,notes:String(b.notes||''),subtotal,dp_percent:dpPercent,dp_amount:dpAmount,balance:subtotal-dpAmount,payment_method:['qris','transfer'].includes(b.payment_method)?b.payment_method:'qris',payment_proof:'',payment_status:'unpaid',status:'pending',admin_note:'',created_at:new Date()};await col('bookings').insertOne(doc);res.status(201).json(doc)}));
app.get('/api/bookings/:code',asyncRoute(async(req,res)=>{const [booking,settings]=await Promise.all([col('bookings').findOne({code:req.params.code.toUpperCase()},{projection:{_id:0}}),col('settings').find({key:{$in:['qris_image','bank_name','bank_account','bank_holder']}}).toArray()]);if(!booking)return res.status(404).json({error:'Kode booking tidak ditemukan.'});res.json({...booking,payment_info:Object.fromEntries(settings.map(x=>[x.key,x.value]))})}));
app.post('/api/bookings/:code/proof',proofUpload.single('proof'),asyncRoute(async(req,res)=>{if(!req.file)return res.status(400).json({error:'Unggah JPG, PNG, WEBP, atau PDF maksimal 5 MB.'});const result=await col('bookings').updateOne({code:req.params.code.toUpperCase()},{$set:{payment_proof:`/uploads/${req.file.filename}`,payment_status:'review'}});if(!result.matchedCount){fs.unlinkSync(req.file.path);return res.status(404).json({error:'Kode booking tidak ditemukan.'})}res.json({message:'Bukti pembayaran berhasil dikirim untuk diperiksa admin.'})}));
app.post('/api/admin/login',rateLimit({windowMs:15*60*1000,limit:8}),asyncRoute(async(req,res)=>{const email=String(req.body.email||'').toLowerCase();const admin=await col('admins').findOne({email});if(!admin||!await bcrypt.compare(String(req.body.password||''),admin.password_hash))return res.status(401).json({error:'Email atau password salah.'});req.session.regenerate(err=>{if(err)return res.status(500).json({error:'Gagal membuat sesi.'});req.session.admin={id:String(admin._id),name:admin.name,email:admin.email,role:admin.role};res.json({admin:req.session.admin})})}));
app.post('/api/admin/logout',auth,(req,res)=>req.session.destroy(()=>res.json({ok:true})));app.get('/api/admin/me',(req,res)=>res.json({admin:req.session.admin||null}));
app.get('/api/admin/dashboard',auth,asyncRoute(async(req,res)=>{const [bookings,expenses,inventory]=await Promise.all([col('bookings').find().sort({created_at:-1}).limit(100).toArray(),col('expenses').find().toArray(),col('inventory').find().sort({name:1}).toArray()]);const stats={total:bookings.length,pending:bookings.filter(x=>x.status==='pending').length,confirmed:bookings.filter(x=>x.status==='confirmed').length,revenue:bookings.filter(x=>['confirmed','completed'].includes(x.status)).reduce((s,x)=>s+Number(x.subtotal||0),0)};res.json({stats,bookings:bookings.map(clean),expenses:expenses.reduce((s,x)=>s+Number(x.amount||0),0),inventory:inventory.map(clean)})}));
app.patch('/api/admin/bookings/:id',auth,asyncRoute(async(req,res)=>{const allowedStatus=['pending','confirmed','completed','cancelled'],allowedPay=['unpaid','review','dp_paid','paid','rejected'];const status=allowedStatus.includes(req.body.status)?req.body.status:undefined,pay=allowedPay.includes(req.body.payment_status)?req.body.payment_status:undefined;if(!status&&!pay)return res.status(400).json({error:'Tidak ada perubahan valid.'});const update={};if(status)update.status=status;if(pay)update.payment_status=pay;if(req.body.admin_note!==undefined)update.admin_note=String(req.body.admin_note);const id=oid(req.params.id);const r=id?await col('bookings').findOneAndUpdate({_id:id},{$set:update},{returnDocument:'after'}):null;if(!r)return res.status(404).json({error:'Booking tidak ditemukan.'});res.json(clean(r))}));
app.get('/api/admin/packages',auth,asyncRoute(async(req,res)=>res.json((await col('packages').find().sort({created_at:1}).toArray()).map(clean))));
app.post('/api/admin/packages',auth,asyncRoute(async(req,res)=>{const b=req.body;const doc={name:String(b.name||'Paket baru'),subtitle:b.subtitle||'',description:b.description||'',price:money(b.price),capacity:b.capacity||'',features:Array.isArray(b.features)?b.features:[],image:b.image||'',active:b.active!==false,created_at:new Date()};const r=await col('packages').insertOne(doc);res.status(201).json({...doc,id:String(r.insertedId)})}));
app.put('/api/admin/packages/:id',auth,asyncRoute(async(req,res)=>{const b=req.body,id=oid(req.params.id);if(!id)return res.status(400).json({error:'ID paket tidak valid.'});const r=await col('packages').findOneAndUpdate({_id:id},{$set:{name:b.name,subtitle:b.subtitle||'',description:b.description||'',price:money(b.price),capacity:b.capacity||'',features:Array.isArray(b.features)?b.features:[],image:b.image||'',active:b.active!==false}},{returnDocument:'after'});if(!r)return res.status(404).json({error:'Paket tidak ditemukan.'});res.json(clean(r))}));
app.delete('/api/admin/packages/:id',auth,asyncRoute(async(req,res)=>{const id=oid(req.params.id);if(id)await col('packages').updateOne({_id:id},{$set:{active:false}});res.json({ok:true})}));
app.get('/api/admin/inventory',auth,asyncRoute(async(req,res)=>res.json((await col('inventory').find().sort({name:1}).toArray()).map(clean))));
app.post('/api/admin/inventory',auth,asyncRoute(async(req,res)=>{const b=req.body,doc={name:b.name,category:b.category||'Audio',quantity:Math.max(0,Number(b.quantity)||0),condition:b.condition||'Baik',notes:b.notes||'',updated_at:new Date()};const r=await col('inventory').insertOne(doc);res.status(201).json({...doc,id:String(r.insertedId)})}));
app.put('/api/admin/inventory/:id',auth,asyncRoute(async(req,res)=>{const b=req.body,id=oid(req.params.id);const r=id?await col('inventory').findOneAndUpdate({_id:id},{$set:{name:b.name,category:b.category||'Audio',quantity:Math.max(0,Number(b.quantity)||0),condition:b.condition||'Baik',notes:b.notes||'',updated_at:new Date()}},{returnDocument:'after'}):null;if(!r)return res.status(404).json({error:'Inventaris tidak ditemukan.'});res.json(clean(r))}));
app.delete('/api/admin/inventory/:id',auth,asyncRoute(async(req,res)=>{const id=oid(req.params.id);if(id)await col('inventory').deleteOne({_id:id});res.json({ok:true})}));
app.get('/api/admin/expenses',auth,asyncRoute(async(req,res)=>res.json((await col('expenses').find().sort({expense_date:-1,created_at:-1}).toArray()).map(clean))));
app.post('/api/admin/expenses',auth,asyncRoute(async(req,res)=>{const b=req.body,doc={title:b.title,amount:money(b.amount),expense_date:b.expense_date||new Date().toISOString().slice(0,10),category:b.category||'Operasional',notes:b.notes||'',created_at:new Date()};const r=await col('expenses').insertOne(doc);res.status(201).json({...doc,id:String(r.insertedId)})}));
app.delete('/api/admin/expenses/:id',auth,asyncRoute(async(req,res)=>{const id=oid(req.params.id);if(id)await col('expenses').deleteOne({_id:id});res.json({ok:true})}));
app.get('/api/admin/settings',auth,asyncRoute(async(req,res)=>res.json(Object.fromEntries((await col('settings').find().toArray()).map(x=>[x.key,x.value])))));
app.put('/api/admin/settings',auth,asyncRoute(async(req,res)=>{for(const [key,value] of Object.entries(req.body)){if(['dp_percent','whatsapp_number','qris_image','bank_name','bank_account','bank_holder'].includes(key))await col('settings').updateOne({key},{$set:{value:String(value)}},{upsert:true})}res.json({ok:true})}));
app.get('/api/admin/report',auth,asyncRoute(async(req,res)=>{const bookings=await col('bookings').find().toArray(),expenses=await col('expenses').find().toArray(),monthlyMap={};for(const b of bookings){const month=(b.created_at instanceof Date?b.created_at:new Date(b.created_at||Date.now())).toISOString().slice(0,7);if(!monthlyMap[month])monthlyMap[month]={month,bookings:0,revenue:0};monthlyMap[month].bookings++;if(['confirmed','completed'].includes(b.status))monthlyMap[month].revenue+=Number(b.subtotal||0)}res.json({monthly:Object.values(monthlyMap).sort((a,b)=>b.month.localeCompare(a.month)).slice(0,12),expenses:expenses.reduce((s,x)=>s+Number(x.amount||0),0)})}));
app.get('*',(req,res)=>res.sendFile(path.join(__dirname,'public','index.html')));
app.use((err,req,res,next)=>{console.error(err);res.status(500).json({error:'Terjadi kesalahan server. Silakan coba lagi.'})});
bootstrap().then(()=>app.listen(PORT,()=>console.log(`MBH AUDIO berjalan di port ${PORT} dengan MongoDB`))).catch(err=>{console.error('Bootstrap gagal:',err);process.exit(1)});
