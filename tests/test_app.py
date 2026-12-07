import os, sys, tempfile, re, secrets
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
_temp=tempfile.TemporaryDirectory()
os.environ['SPENDSMART_DB']=str(Path(_temp.name)/'test.db')
from app import app, db
from fastapi.testclient import TestClient

def csrf(c,path):
    return re.search(r'name="csrf" value="([^"]+)"',c.get(path).text).group(1)
def signup(c,email):
    r=c.post('/register',data=dict(csrf=csrf(c,'/register'),name='Student',email=email,password='example-password')); assert r.status_code==200 and 'Hi, Student.' in r.text

def test_full_journey_and_privacy():
    a,b=TestClient(app),TestClient(app)
    assert a.get('/history',follow_redirects=False).status_code==303
    signup(a,'a@example.test'); signup(b,'b@example.test')
    fields=dict(description='Private groceries',amount='12.34',category='Food and Dining',spent_on=date.today().isoformat())
    r=a.post('/expense/new',data=dict(csrf=csrf(a,'/expense/new'),request_id=secrets.token_urlsafe(24),**fields)); assert 'Private groceries' in r.text and '$12.34' in r.text
    assert '$12.34' in a.get('/dashboard').text
    assert 'Private groceries' not in b.get('/history').text
    with db() as c: eid=c.execute('SELECT id FROM expenses WHERE description=?',('Private groceries',)).fetchone()[0]; assert 'example-password' not in c.execute('SELECT password_hash FROM users LIMIT 1').fetchone()[0]
    assert b.get(f'/expense/{eid}/edit').status_code==404
    assert b.post(f'/expense/{eid}/edit',data=dict(csrf=csrf(b,'/history'),**fields)).status_code==404
    assert b.post(f'/expense/{eid}/delete',data=dict(csrf=csrf(b,'/history'))).status_code==404
    assert a.post('/expense/new',data=dict(csrf='bad',request_id=secrets.token_urlsafe(24),**fields)).status_code==403
    invalid=dict(fields,amount='-5'); assert 'Enter an amount' in a.post('/expense/new',data=dict(csrf=csrf(a,'/expense/new'),request_id=secrets.token_urlsafe(24),**invalid)).text
    assert 'Private groceries' in a.get('/history').text
    assert 'Account updated successfully' in a.post('/account',data=dict(csrf=csrf(a,'/account'),name='Updated Student',email='updated@example.test')).text
    a.post('/logout',data=dict(csrf=csrf(a,'/history'))); assert a.get('/history',follow_redirects=False).status_code==303
    assert 'Hi, Updated Student.' in a.post('/login',data=dict(csrf=csrf(a,'/login'),email='updated@example.test',password='example-password')).text
    assert 'Private groceries' in a.get('/history').text
    assert '$15.00' in a.post(f'/expense/{eid}/edit',data=dict(csrf=csrf(a,f'/expense/{eid}/edit'),**dict(fields,amount='15.00'))).text
    assert 'Private groceries' not in a.post(f'/expense/{eid}/delete',data=dict(csrf=csrf(a,'/history'))).text


def test_wrong_password():
    a=TestClient(app); signup(a,'wrong@example.test'); a.post('/logout',data=dict(csrf=csrf(a,'/history')))
    r=a.post('/login',data=dict(csrf=csrf(a,'/login'),email='wrong@example.test',password='incorrect'))
    assert 'Invalid email or password.' in r.text
    assert a.get('/history',follow_redirects=False).status_code==303

def test_expired_session():
    a=TestClient(app); signup(a,'expired@example.test'); token=a.cookies.get('spendsmart_session')
    from app import digest
    form=csrf(a,'/expense/new')
    with db() as c: c.execute('UPDATE sessions SET expires=0 WHERE token=?',(digest(token),))
    assert a.get('/history',follow_redirects=False).headers['location']=='/login'
    assert a.post('/expense/new',data=dict(csrf=form,request_id=secrets.token_urlsafe(24),description='Expired',amount='1.00',category='Other',spent_on=date.today().isoformat())).status_code==403

def test_repeat_save():
    a=TestClient(app); signup(a,'repeat@example.test')
    page=a.get('/expense/new').text
    key=re.search(r'name="request_id" value="([^"]+)"',page).group(1)
    data=dict(csrf=csrf(a,'/history'),request_id=key,description='Repeat groceries',amount='12.34',category='Food and Dining',spent_on=date.today().isoformat())
    assert a.post('/expense/new',data=data).status_code==200
    assert a.post('/expense/new',data=data).status_code==200
    with db() as c: assert c.execute('SELECT COUNT(*) FROM expenses WHERE description=?',('Repeat groceries',)).fetchone()[0]==1
    data['request_id']=secrets.token_urlsafe(24)
    a.post('/expense/new',data=data)
    with db() as c: assert c.execute('SELECT COUNT(*) FROM expenses WHERE description=?',('Repeat groceries',)).fetchone()[0]==2

def test_password_update():
    a=TestClient(app); signup(a,'change@example.test')
    r=a.post('/account/password',data=dict(csrf=csrf(a,'/account'),current_password='bad',new_password='new-password-123'))
    assert 'Current password is incorrect' in r.text
    r=a.post('/account/password',data=dict(csrf=csrf(a,'/account'),current_password='example-password',new_password='new-password-123'))
    assert 'Account updated successfully' in r.text
    a.post('/logout',data=dict(csrf=csrf(a,'/account')))
    assert 'Invalid email or password' in a.post('/login',data=dict(csrf=csrf(a,'/login'),email='change@example.test',password='example-password')).text
    assert 'Hi, Student.' in a.post('/login',data=dict(csrf=csrf(a,'/login'),email='change@example.test',password='new-password-123')).text


def test_history_search_and_filter():
    a,b=TestClient(app),TestClient(app)
    signup(a,'filter-a@example.test'); signup(b,'filter-b@example.test')
    for client,desc,cat in [(a,'Grocery apples','Food and Dining'),(a,'Grocery bag','Shopping'),(a,'Bus ticket','Transportation'),(b,'Grocery secret','Food and Dining')]:
        assert client.post('/expense/new',data=dict(csrf=csrf(client,'/expense/new'),request_id=secrets.token_urlsafe(24),description=desc,amount='24.50',category=cat,spent_on=date.today().isoformat())).status_code==200
    r=a.get('/history',params={'q':'GROCERY','category':'Food and Dining'})
    assert r.status_code==200 and 'Grocery apples' in r.text and 'Showing 1 of 3 expenses.' in r.text
    assert all(x not in r.text for x in ['Grocery bag','Bus ticket','Grocery secret'])
    assert 'Showing 2 of 3 expenses.' in a.get('/history',params={'q':'grocery'}).text
    assert 'Bus ticket' in a.get('/history',params={'category':'Transportation'}).text
    assert 'No matching expenses found' in a.get('/history',params={'q':'nonexistent'}).text
    assert 'Showing 3 of 3 expenses.' in a.get('/history').text
    assert 'Grocery apples' not in b.get('/history',params={'q':'grocery'}).text
    assert a.get('/history',params={'q':"%' OR 1=1 --"}).status_code==200
    a.post('/logout',data=dict(csrf=csrf(a,'/history')))
    assert a.get('/history?q=grocery',follow_redirects=False).headers['location']=='/login'
    a.post('/login',data=dict(csrf=csrf(a,'/login'),email='filter-a@example.test',password='example-password'))
    assert 'Grocery apples' in a.get('/history',params={'q':'grocery','category':'Food and Dining'}).text
