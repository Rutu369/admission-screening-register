"""Run with python app.py. Uses only the standard library."""
import csv
import io
import json
import mimetypes
import secrets
import sqlite3
import threading
import time
import webbrowser
from datetime import date, datetime
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from engine import ROOT, Register, correct, require, score, profile, STAFF, STAGES, DOCS

DATA = ROOT/'data'
SESSIONS = {}
LOCK = threading.Lock()


def allowed(user, *roles):
    if user['role'] not in roles:
        raise PermissionError('R-09 · Access denied for this role.')


def access(user, a):
    if user['role']=='Applicant' and user['id']!=a['user_id']:
        raise PermissionError('R-09 · Only your own record is available.')


def search(reg, query):
    term = query.get('q','').strip().lower()
    if term.startswith('a') and term[1:].isdigit():
        term = term[1:]
    results = reg.rows('''SELECT a.id,a.name,a.phone,a.stage,a.quota,a.final,p.name course,p.active,a.programme,
        a.alternate,a.email,a.pcm,a.entrance,a.fee FROM applicants a JOIN programmes p ON a.programme=p.id
        WHERE (instr(lower(a.name),?) OR instr(a.phone,?) OR instr(CAST(a.id AS TEXT),?))
        AND (?='' OR a.stage=?) ORDER BY a.id''',term,term,term,query.get('stage',''),query.get('stage',''))
    for a in results:
        a['status'] = reg.screen(a)['status']
    return [a for a in results if not query.get('status') or query['status']==a['status']]


def history(reg, app=None, day=''):
    return reg.rows('''SELECT l.*,u.name reviewer FROM audit_logs l JOIN users u ON l.actor=u.id
        WHERE (? IS NULL OR application=?) AND (?='' OR date(time)=?) ORDER BY l.id DESC''',app,app,day,day)


def handle(reg,user,d):
    action=d['action']
    if action=='register':
        if user:
            allowed(user,'Clerk')
            reg.actor=user['id']
        return {'id':reg.register(d)}
    require(user,'Sign in first.')
    reg.actor=user['id']
    if action=='me':
        owner = reg.rows('SELECT id FROM applicants WHERE user_id=?',user['id'])
        return dict(user=user,own=owner[0]['id'] if owner else None,programmes=reg.rows('SELECT * FROM programmes'),
                    stages=STAGES,today=str(date.today()))
    if action=='list':
        allowed(user,*STAFF)
        items=search(reg,d)
        if user['role']=='Clerk':
            waiting={row['application'] for row in reg.rows("SELECT application FROM documents WHERE status='Uploaded'")}
            for a in items:
                a['review']=a['id'] in waiting and a['stage']<=2
            items.sort(key=lambda a:(not a['review'],a['stage']>2,-a['id']))
        start=max(0,int(d.get('page',0)))*20
        return dict(items=items[start:start+20],total=len(items),counts={k:sum(a['status']==k for a in items)
                    for k in ['Ready','Blocked','Approved','Rejected']})
    if action=='reports':
        allowed(user,*STAFF)
        return dict(groups=reg.rows('''SELECT stage,quota,final,count(*) n FROM applicants GROUP BY stage,quota,final'''),
                    daily=history(reg,day=d['day']))
    if action=='audit':
        allowed(user,*STAFF)
        return dict(logs=history(reg,day=d.get('day','')), events=reg.rows('''SELECT e.*,u.name FROM events e JOIN users u ON e.actor=u.id
                   WHERE ?='' OR date(time)=? ORDER BY e.id DESC''',d.get('day',''),d.get('day','')))
    if action in ('admin','newStaff','role','rule','backup','restore'):
        allowed(user,'Administrator')
        backups=DATA/'backups'
        backups.mkdir(parents=True,exist_ok=True)
        if action=='admin':
            return dict(staff=reg.rows("SELECT id,name,role,login,active FROM users WHERE role!='Applicant'"),
                        rules=reg.rows('SELECT * FROM rule_parameters ORDER BY programme,key,valid_from DESC'),
                        backups=sorted([x.name for x in backups.glob('*.sqlite')],reverse=True))
        if action=='newStaff':
            require(d['role'] in STAFF,'Invalid staff role.')
            uid=reg.account(d['name'],d['login'],d['password'],d['role'])
            reg.event(f'Created staff account #{uid}')
        elif action=='role':
            uid=int(d['uid'])
            require(uid!=reg.actor and d['role'] in STAFF,'Cannot change this account.')
            reg.run("UPDATE users SET role=?,active=? WHERE id=? AND role!='Applicant'",d['role'],int(d['active']),uid)
            reg.event(f'Updated staff #{uid} to {d["role"]}, active={d["active"]}')
        elif action=='rule':
            require(date.fromisoformat(d['start'])>=date.today(),'Use today or a future start date.')
            ver=reg.add_rule(int(d['programme']),d['key'],d['value'],d['start'],d['end'],d.get('replace')=='yes')
            reg.event(f'Added {d["key"]} rule version #{ver}')
        else:
            filename=datetime.now().strftime('%Y-%m-%d_%H%M%S_%f.sqlite')
            with sqlite3.connect(backups/filename) as dest:
                reg.db.backup(dest)
            dest.close()
            if action=='restore':
                name=d['file']
                require(name in [x.name for x in backups.glob('*.sqlite')],'Backup unavailable.')
                with sqlite3.connect(backups/name) as src:
                    require(src.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Backup damaged.')
                    src.backup(reg.db)
                src.close()
                SESSIONS.clear()
                return {'logout':True}
            reg.event('Backup created '+filename)
        return {}
    app=int(d['id'])
    a=reg.record(app)
    access(user,a)
    if action=='detail':
        return dict(a=a,docs=reg.documents(app),check=reg.screen(a),logs=history(reg,app))
    require(a['final']=='Pending' and a['revision']==int(d['revision']),'Record changed or closed. Reload it.')
    if action=='decide':
        allowed(user,'Officer')
        return reg.decide(app,a['revision'],d['result'],int(d['target']),d['rationale'])
    if action=='profile':
        allowed(user,'Clerk','Applicant')
        require(a['stage']==1,'R-09 · Registration closed.')
        reg.run('UPDATE applicants SET name=?,phone=?,email=?,alternate=?,programme=?,quota=? WHERE id=?',*profile(d),app)
        reg.run('UPDATE users SET name=? WHERE id=?',d['name'].strip(),a['user_id'])
        reg.event('Profile updated',app)
    elif action=='upload':
        allowed(user,'Clerk','Applicant')
        require(a['stage']<=2,'R-09 · Uploads closed.')
        reg.upload(app,int(d['kind']),d['file'])
    elif action=='scores':
        allowed(user,'Applicant','Clerk')
        require(a['stage']<=2 and reg.documents(app).get(1,{}).get('status')!='Verified','Marks are locked after verification.')
        score(d['pcm'])
        if d.get('entrance'):
            score(d['entrance'])
        reg.run('UPDATE applicants SET pcm=?,entrance=? WHERE id=?',d['pcm'],d.get('entrance') or None,app)
        reg.event('Submitted scores updated',app)
    elif action=='review':
        allowed(user,'Clerk')
        require(a['stage']<=2,'Verification is closed.')
        require(d.get('status1') or d.get('status2'),'Choose a status for at least one document.')
        for kind in DOCS:
            status=d.get('status'+str(kind))
            if status:
                reg.verify(app,kind,status,d.get('note'+str(kind),'').strip())
    elif action=='verify':
        allowed(user,'Clerk')
        require(a['stage']<=2,'R-09 · Verification closed.')
        reg.verify(app,int(d['kind']),d['status'],d['note'])
    elif action=='marks':
        allowed(user,'Officer','Clerk')
        require(a['stage']==3,'R-09 · Eligibility edits closed.')
        for k in ('pcm','entrance'):
            if d[k]:
                score(d[k])
        reg.run('UPDATE applicants SET pcm=?,entrance=?,fee=? WHERE id=?',d['pcm'] or None,d['entrance'] or None,d['fee'],app)
        reg.event('Academic scores and fee status updated',app)
    else:
        raise ValueError('Unknown action.')
    reg.run('UPDATE applicants SET revision=revision+1 WHERE id=?',app)
    return {}


class Web(BaseHTTPRequestHandler):
    def send(self, body, mime='application/json', status=200, filename=None, cookie=None):
        if not isinstance(body,bytes):
            body=json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        if filename:
            self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        if cookie is not None:
            self.send_header('Set-Cookie','session='+cookie+'; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self,reg):
        url=urlsplit(self.path)
        if url.path in ('/','/style.css','/app.js','/sample.pdf'):
            path=ROOT/'static'/(url.path[1:] or 'index.html')
            return self.send(path.read_bytes(),mimetypes.guess_type(path.name)[0])
        if url.path=='/favicon.ico':
            return self.send(b'',status=204)
        token=SimpleCookie(self.headers.get('Cookie','')).get('session')
        sid=token.value if token else ''
        uid,expiry=SESSIONS.get(sid,(0,0))
        users=reg.rows('SELECT id,name,role FROM users WHERE id=? AND active',uid) if expiry>time.time() else []
        user=users[0] if users else None
        if url.path=='/api' and self.command=='POST':
            require(self.headers.get('Content-Type')=='application/json','Expected JSON.')
            size=int(self.headers['Content-Length'])
            require(0<size<5700000,'Request too large. Limit uploads to 2 MB.')
            d=json.loads(self.rfile.read(size))
            if d['action']=='login':
                rows=reg.rows('SELECT * FROM users WHERE login=? AND active',d['login'].strip())
                require(rows and correct(d['password'],rows[0]['password_hash']),'Invalid login or password.')
                token=secrets.token_urlsafe(32)
                SESSIONS.pop(sid,None)
                SESSIONS[token]=(rows[0]['id'],time.time()+8*3600)
                return self.send({},cookie=token)
            if d['action']=='logout':
                SESSIONS.pop(sid,None)
                return self.send({},cookie='')
            if not user and d['action']!='register':
                return self.send({'error':'Sign in again.'},status=401)
            with reg.db:
                if d['action'] not in ('backup','restore'):
                    reg.run('BEGIN IMMEDIATE')
                response=handle(reg,user,d)
            # Only issue the new applicant's session after registration commits.
            # A clerk registering another student keeps their own session.
            if d['action']=='register' and not user:
                token=secrets.token_urlsafe(32)
                SESSIONS[token]=(reg.actor,time.time()+8*3600)
                return self.send(response,cookie=token)
            return self.send(response)
        if not user:
            return self.send({'error':'Sign in again.'},status=401)
        q={k:v[0] for k,v in parse_qs(url.query).items()}
        if url.path=='/document':
            app,kind=int(q['id']),int(q['kind'])
            allowed(user,'Applicant','Clerk','Officer')
            access(user,reg.record(app))
            f=reg.one('SELECT content,mime FROM documents WHERE application=? AND type=? AND content IS NOT NULL',app,kind)
            return self.send(f['content'],f['mime'],filename=DOCS[kind]+mimetypes.guess_extension(f['mime']))
        if url.path=='/export':
            allowed(user,*STAFF)
            out=io.StringIO()
            writer=csv.writer(out)
            writer.writerow(['Application','Name','Programme','Quota','Stage','Status','PCM','Entrance'])
            for a in search(reg,q):
                name=a['name']
                writer.writerow(['A'+str(a['id']),"'"+name if name[0] in '=+-@' else name,a['course'],a['quota'],STAGES[a['stage']-1],a['status'],a['pcm'],a['entrance']])
            return self.send(out.getvalue().encode('utf-8-sig'),'text/csv',filename='register.csv')
        self.send({},status=404)

    def do_GET(self):
        with LOCK:
            reg=None
            try:
                reg=Register(DATA/'register.sqlite')
                self.dispatch(reg)
            except PermissionError as exc:
                self.send({'error':str(exc)},status=403)
            except sqlite3.IntegrityError as exc:
                msg=str(exc)
                if 'users.login' in msg:
                    msg='This username already exists. If you just applied, sign in to check your application.'
                self.send({'error':msg},status=400)
            except (ValueError,KeyError,TypeError,AttributeError,OverflowError,IndexError) as exc:
                self.send({'error':str(exc) if type(exc)==ValueError else 'Check the submitted fields.'},status=400)
            except sqlite3.OperationalError as exc:
                if 'locked' in str(exc).lower() or 'busy' in str(exc).lower():
                    msg='Database busy. Finish any edits in DB Browser for SQLite, close the database and retry.'
                else:
                    msg='Cannot access the database. Check that the project folder is writable and restart Python.'
                self.send({'error':msg},status=503)
            except sqlite3.Error:
                self.send({'error':'Database operation refused. Check the record and try again.'},status=409)
            finally:
                if reg is not None:
                    reg.db.close()
    do_POST=do_GET


if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    path=DATA/'register.sqlite'
    if not path.exists():
        print('Preparing fictional applications...',flush=True)
        temp=DATA/('setup-'+secrets.token_hex(6)+'.sqlite')
        db=Register(temp)
        db.setup()
        db.db.close()
        temp.replace(path)
    server=ThreadingHTTPServer(('127.0.0.1',8765),Web)
    address='http://127.0.0.1:8765'
    print('Admission Register at',address,' - Press Ctrl+C to stop.',flush=True)
    if not __import__('sys').argv[1:]:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
