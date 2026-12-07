import os, secrets, sqlite3, hashlib, hmac, time, re
from datetime import date
from decimal import Decimal, InvalidOperation
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE=Path(__file__).resolve().parent
DB=Path(os.environ.get('SPENDSMART_DB',BASE/'spendsmart.db'))
SECURE=os.environ.get('SPENDSMART_SECURE_COOKIE')=='1'
CATEGORIES=['Food and Dining','Transportation','Shopping','Entertainment','Housing and Utilities','Education','Health and Fitness','Other']
app=FastAPI(title='SpendSmart',docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
views=Jinja2Templates(directory=BASE/'templates')
@contextmanager
def db():
    con=sqlite3.connect(DB); con.row_factory=sqlite3.Row; con.execute('PRAGMA foreign_keys=ON')
    try:
        yield con; con.commit()
    except Exception:
        con.rollback(); raise
    finally: con.close()
def init():
    with db() as c: c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,description TEXT NOT NULL,amount_cents INTEGER NOT NULL CHECK(amount_cents>0),category TEXT NOT NULL,spent_on TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS expense_owner_date ON expenses(user_id,spent_on);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,csrf TEXT NOT NULL,expires INTEGER NOT NULL);''')
    with db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS save_requests(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, request_id TEXT NOT NULL, PRIMARY KEY(user_id,request_id))')
init()
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
def hash_password(password):
    salt=secrets.token_bytes(16); key=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1); return salt.hex()+':'+key.hex()
def verify(password,stored):
    salt,key=stored.split(':'); return hmac.compare_digest(hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),key)
def session(request):
    token=request.cookies.get('spendsmart_session','')
    with db() as c:
        return c.execute('SELECT s.*,u.name,u.email FROM sessions s LEFT JOIN users u ON u.id=s.user_id WHERE token=? AND expires>?',(digest(token),int(time.time()))).fetchone()
def new_session(response,user_id=None,old=None):
    token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32)
    with db() as c:
        c.execute('DELETE FROM sessions WHERE expires<=?',(int(time.time()),))
        if old: c.execute('DELETE FROM sessions WHERE token=?',(old['token'],))
        c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(digest(token),user_id,csrf,int(time.time())+86400))
    response.set_cookie('spendsmart_session',token,httponly=True,samesite='lax',secure=SECURE,max_age=86400)
    return csrf

def redirect(path): return RedirectResponse(path,status_code=303)
def check(request,csrf,auth=False):
    s=session(request)
    if not s or not hmac.compare_digest(s['csrf'],csrf): raise HTTPException(403,'Invalid form token; reload the page.')
    if auth and not s['user_id']: raise HTTPException(401,'Sign in required')
    return s
def render(request,page,s=None,**kw):
    s=s if s is not None else session(request)
    return views.TemplateResponse(request=request,name='page.html',context=dict(page=page,s=s,csrf=s['csrf'] if s else '',categories=CATEGORIES,today=date.today().isoformat(),**kw))
def public(request,page,error=None):
    s=session(request)
    if s and s['user_id']: return redirect('/dashboard')
    if s: return render(request,page,s,error=error)
    response=render(request,page,error=error); csrf=new_session(response)
    # Render with the newly issued CSRF value, preserving the cookie header.
    updated=views.TemplateResponse(request=request,name='page.html',context=dict(page=page,s=None,csrf=csrf,error=error,categories=CATEGORIES,today=date.today().isoformat()))
    updated.headers['set-cookie']=response.headers['set-cookie']; return updated
@app.middleware('http')
async def security_headers(request,call_next):
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='no-referrer'; response.headers['Cache-Control']='no-store'
    response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    return response
@app.get('/')
def home(request:Request):
    s=session(request); return redirect('/dashboard' if s and s['user_id'] else '/login')
@app.get('/login')
def login_page(request:Request): return public(request,'login')
@app.get('/register')
def register_page(request:Request): return public(request,'register')
def valid_profile(name,email): return 1<=len(name)<=80 and len(email)<=254 and bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email))
@app.post('/register')
def register(request:Request,csrf:str=Form(...),name:str=Form(...),email:str=Form(...),password:str=Form(...)):
    s=check(request,csrf); name=name.strip(); email=email.strip().lower()
    if not valid_profile(name,email) or not 8<=len(password)<=128: return public(request,'register','Enter a valid name, email, and password (8–128 characters).')
    try:
        with db() as c: uid=c.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(name,email,hash_password(password))).lastrowid
    except sqlite3.IntegrityError: return public(request,'register','Unable to register with that email.')
    r=redirect('/dashboard'); new_session(r,uid,s); return r
@app.post('/login')
def login(request:Request,csrf:str=Form(...),email:str=Form(...),password:str=Form(...)):
    s=check(request,csrf)
    with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(email.strip().lower(),)).fetchone()
    if not u or len(password)>128 or not verify(password,u['password_hash']): return public(request,'login','Invalid email or password.')
    r=redirect('/dashboard'); new_session(r,u['id'],s); return r
@app.post('/logout')
def logout(request:Request,csrf:str=Form(...)):
    s=check(request,csrf,True)
    with db() as c: c.execute('DELETE FROM sessions WHERE token=?',(s['token'],))
    r=redirect('/login'); r.delete_cookie('spendsmart_session'); return r
def money(cents): return f'${cents/100:,.2f}'
views.env.filters['money']=money
@app.get('/dashboard')
def dashboard(request:Request):
    s=session(request)
    if not s or not s['user_id']: return redirect('/login')
    with db() as c:
        month=date.today().strftime('%Y-%m'); rows=c.execute('SELECT * FROM expenses WHERE user_id=? AND substr(spent_on,1,7)=? ORDER BY spent_on DESC,id DESC',(s['user_id'],month)).fetchall()
    total=sum(x['amount_cents'] for x in rows); groups=[(cat,sum(x['amount_cents'] for x in rows if x['category']==cat)) for cat in CATEGORIES]; groups=sorted([(cat,v,round(v*100/total) if total else 0) for cat,v in groups if v],key=lambda x:-x[1])
    return render(request,'dashboard',s,rows=rows[:5],total=total,count=len(rows),groups=groups,month=date.today().strftime('%B %Y'))
@app.get('/history')
def history(request:Request,q:str='',category:str=''):
    s=session(request)
    if not s or not s['user_id']: return redirect('/login')
    q=q.strip()[:120]
    category=category if category in CATEGORIES else ''
    sql='SELECT * FROM expenses WHERE user_id=?'
    params=[s['user_id']]
    if q:
        sql+=' AND instr(lower(description),lower(?))>0'; params.append(q)
    if category:
        sql+=' AND category=?'; params.append(category)
    with db() as c:
        rows=c.execute(sql+' ORDER BY spent_on DESC,id DESC',params).fetchall()
        total=c.execute('SELECT COUNT(*) FROM expenses WHERE user_id=?',(s['user_id'],)).fetchone()[0]
    return render(request,'history',s,rows=rows,q=q,selected_category=category,total=total)
@app.get('/expense/new')
def new_expense(request:Request):
    s=session(request)
    if not s or not s['user_id']: return redirect('/login')
    return render(request,'expense',s,entry=None,error=None,request_id=secrets.token_urlsafe(24))
def validate_expense(description,amount,category,spent_on):
    description=description.strip()
    if not 1<=len(description)<=120 or category not in CATEGORIES: raise ValueError('Enter a valid description and category.')
    if not re.fullmatch(r'\d{1,7}(\.\d{1,2})?',amount): raise ValueError('Enter an amount with up to two decimal places.')
    cents=int(Decimal(amount)*100)
    if not 1<=cents<=999999999: raise ValueError('Amount must be between $0.01 and $9,999,999.99.')
    try: day=date.fromisoformat(spent_on)
    except ValueError: raise ValueError('Enter a valid date.')
    if day>date.today(): raise ValueError('Date cannot be in the future.')
    return description,cents,category,day.isoformat()
@app.post('/expense/new')
def add(request:Request,request_id:str=Form(...),csrf:str=Form(...),description:str=Form(...),amount:str=Form(...),category:str=Form(...),spent_on:str=Form(...)):
    s=check(request,csrf,True)
    if not re.fullmatch(r'[A-Za-z0-9_-]{32}',request_id): raise HTTPException(400,'Invalid save request')
    try: values=validate_expense(description,amount,category,spent_on)
    except ValueError as e: return render(request,'expense',s,entry=dict(description=description,amount=amount,category=category,spent_on=spent_on),error=str(e),request_id=request_id)
    with db() as c:
        inserted=c.execute('INSERT OR IGNORE INTO save_requests VALUES(?,?)',(s['user_id'],request_id)).rowcount
        if inserted: c.execute('INSERT INTO expenses(user_id,description,amount_cents,category,spent_on) VALUES(?,?,?,?,?)',(s['user_id'],*values))
    return redirect('/history')
def owned(c,uid,eid):
    x=c.execute('SELECT * FROM expenses WHERE id=? AND user_id=?',(eid,uid)).fetchone()
    if not x: raise HTTPException(404,'Expense not found')
    return x
@app.get('/expense/{eid}/edit')
def edit_page(request:Request,eid:int):
    s=session(request)
    if not s or not s['user_id']: return redirect('/login')
    with db() as c: entry=dict(owned(c,s['user_id'],eid)); entry['amount']=f"{entry['amount_cents']/100:.2f}"
    return render(request,'expense',s,entry=entry,error=None)
@app.post('/expense/{eid}/edit')
def edit(request:Request,eid:int,csrf:str=Form(...),description:str=Form(...),amount:str=Form(...),category:str=Form(...),spent_on:str=Form(...)):
    s=check(request,csrf,True)
    with db() as c:
        owned(c,s['user_id'],eid)
        try: values=validate_expense(description,amount,category,spent_on)
        except ValueError as e: return render(request,'expense',s,entry=dict(id=eid,description=description,amount=amount,category=category,spent_on=spent_on),error=str(e))
        c.execute('UPDATE expenses SET description=?,amount_cents=?,category=?,spent_on=? WHERE id=? AND user_id=?',(*values,eid,s['user_id']))
    return redirect('/history')
@app.post('/expense/{eid}/delete')
def delete(request:Request,eid:int,csrf:str=Form(...)):
    s=check(request,csrf,True)
    with db() as c: owned(c,s['user_id'],eid); c.execute('DELETE FROM expenses WHERE id=? AND user_id=?',(eid,s['user_id']))
    return redirect('/history')
@app.get('/account')
def account(request:Request):
    s=session(request)
    if not s or not s['user_id']: return redirect('/login')
    return render(request,'account',s,error=None,saved=request.query_params.get('saved')=='1')
@app.post('/account')
def update(request:Request,csrf:str=Form(...),name:str=Form(...),email:str=Form(...)):
    s=check(request,csrf,True); name=name.strip(); email=email.strip().lower()
    if not valid_profile(name,email): return render(request,'account',s,error='Enter a valid name and email.',saved=False)
    try:
        with db() as c: c.execute('UPDATE users SET name=?,email=? WHERE id=?',(name,email,s['user_id']))
    except sqlite3.IntegrityError: return render(request,'account',s,error='Email is unavailable.',saved=False)
    return redirect('/account?saved=1')

@app.post('/account/password')
def change_password(request:Request,csrf:str=Form(...),current_password:str=Form(...),new_password:str=Form(...)):
    s=check(request,csrf,True)
    with db() as c:
        u=c.execute('SELECT password_hash FROM users WHERE id=?',(s['user_id'],)).fetchone()
        if len(current_password)>128 or not verify(current_password,u['password_hash']): return render(request,'account',s,error='Current password is incorrect.',saved=False)
        if not 8<=len(new_password)<=128: return render(request,'account',s,error='New password must be 8–128 characters.',saved=False)
        c.execute('UPDATE users SET password_hash=? WHERE id=?',(hash_password(new_password),s['user_id']))
        c.execute('DELETE FROM sessions WHERE user_id=?',(s['user_id'],))
    r=redirect('/account?saved=1'); new_session(r,s['user_id']); return r
