"""Admission rules and transactional operations shared by the web app and tests."""
import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = ['Registration', 'Document Verification', 'Eligibility', 'Final Decision']
NEXT = {1: [2], 2: [3], 3: [4], 4: []}
DOCS = {1: 'Marksheet', 2: 'ID proof'}
RULES = {
    'required': (2, 'R-05', 3), 'freshness': (2, 'S-01', 7),
    'minimum': (3, 'R-07', 0), 'maximum': (3, 'R-07', 10000),
    'precision': (3, 'R-07', 2), 'cutoff': (3, 'R-08', 4500)
}
STAFF = ['Clerk', 'Officer', 'Management', 'Administrator']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def password_hash(password, salt=None):
    salt = salt or os.urandom(16).hex()
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000)
    return salt + ':' + key.hex()


def correct(password, stored):
    return hmac.compare_digest(stored, password_hash(password, stored.split(':')[0]))


def score(raw):
    require(re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,2})?', raw) and Decimal(raw) <= 100,
            'R-07 · Enter a score from 0 to 100 with at most two decimal places.')
    return int(Decimal(raw) * 100)


def percent(n):
    return f'{n / 100:.2f}%'


def profile(data):
    name, phone, email, alt = [data.get(k, '').strip() for k in ('name','phone','email','alternate')]
    require(0 < len(name) <= 80 and re.fullmatch('[0-9]{10}', phone), 'R-02 · Name and 10-digit phone required.')
    require(not alt or re.fullmatch('[0-9]{10}', alt), 'Check the alternate phone.')
    require(not email or re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email), 'Check the email address.')
    require(data['quota'] in ['Govt','Management','COMEDK'], 'Select a valid quota.')
    return name, phone, email, alt, int(data['programme']), data['quota']


class Register:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.actor = 0
        self.db.create_function('current_actor', 0, lambda: self.actor)

        # Upgrade existing demo databases, including restored snapshots, in place.
        if self.db.execute("PRAGMA user_version").fetchone()[0]==0 and self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='trigger' AND name='marks_guard'").fetchone():
            schema=(ROOT/'database/schema.sql').read_text(encoding='utf-8')
            guards=schema.split('-- BEGIN review permissions')[1].split('-- END review permissions')[0]
            self.db.executescript("BEGIN IMMEDIATE; DROP TRIGGER marks_guard; DROP TRIGGER document_insert;"
                                  +guards+"PRAGMA user_version=1; COMMIT;")

    def rows(self, sql, *args):
        return [dict(row) for row in self.db.execute(sql, args)]

    def one(self, sql, *args):
        result = self.rows(sql, *args)
        require(result, 'Record unavailable.')
        return result[0]

    def run(self, sql, *args):
        return self.db.execute(sql, args).lastrowid

    def event(self, detail, app=None):
        self.run('INSERT INTO events(actor,application,detail) VALUES(?,?,?)',self.actor,app,detail)

    def account(self, name, login, password, role):
        require(re.fullmatch('[a-zA-Z0-9_.-]{3,40}',login), 'Use 3–40 letters, numbers, dots, hyphens or underscores for login.')
        require(8 <= len(password) <= 128, 'Use 8–128 characters for the password.')
        return self.run('INSERT INTO users(name,login,password_hash,role) VALUES(?,?,?,?)',
                        name.strip(), login, password_hash(password),role)

    def register(self, data):
        values = profile(data)
        require(self.rows('SELECT id FROM programmes WHERE id=? AND active',values[4]),'R-03 · Inactive programme.')
        pcm=data.get('pcm','')
        score(pcm)
        entrance=data.get('entrance','')
        if entrance:
            score(entrance)
        owner = self.account(values[0], data['login'], data['password'], 'Applicant')
        app=self.run('INSERT INTO applicants(user_id,name,phone,email,alternate,programme,quota,pcm,entrance) VALUES(?,?,?,?,?,?,?,?,?)',
                     owner,*values,pcm,entrance or None)
        if not self.actor:
            self.actor=owner
        for kind,key in [(1,'marksheet'),(2,'identity')]:
            if data.get(key):
                self.upload(app,kind,data[key])
        return app

    def record(self, app):
        return self.one('''SELECT a.*,p.name course,p.active FROM applicants a
                         JOIN programmes p ON p.id=a.programme WHERE a.id=?''',app)

    def documents(self, app):
        return {d['type']: d for d in self.rows('''SELECT type,status,reviewer,reviewed_at,note,
                u.name clerk,content IS NOT NULL present FROM documents d LEFT JOIN users u ON u.id=d.reviewer
                WHERE application=?''',app)}

    def screen(self, a, action='Preview', target=None, rationale=''):
        """Visit every applicable rule, collecting all failures separately from warnings."""
        problems, warnings = [], []
        stage = a['stage']
        docs = self.documents(a['id'])
        rules = {r['key']:r for r in self.rows('SELECT * FROM active_rules WHERE programme=? AND stage<=?',a['programme'],stage)}
        values = {k:r['value'] for k,r in rules.items()}
        if not a['id']:
            problems.append('R-01 · Application ID missing.')
        if not a['name'].strip() or not a['phone'].strip():
            problems.append('R-02 · Name and phone required.')
        if not a['active']:
            problems.append('R-03 · Programme is inactive.')
        if action == 'Advanced' and target not in NEXT[stage]:
            problems.append('R-04 · Only the immediate next stage is allowed.')
        if action in ('Approved','Rejected'):
            if stage != 4:
                problems.append('R-04 · Final decisions require the Final Decision stage.')
            if not rationale.strip():
                problems.append('R-10 · Write a rationale for the final decision.')
        for k,(s,rid,_) in RULES.items():
            if s <= stage and k not in values:
                problems.append(f'{rid} · No active {k} rule. Contact the administrator.')
        if not a['alternate'] or not a['email']:
            warnings.append('S-02 · Add an email and alternate contact number.')
        for key, name in DOCS.items():
            if not values.get('required',0) & key:
                continue
            doc = docs.get(key,{})
            if not doc.get('present'):
                problems.append(f'R-05 · {name} is missing. Upload a copy.')
            elif doc['status']!='Verified' or not doc['reviewer'] or not doc['reviewed_at']:
                problems.append(f'R-06 · {name} is {doc["status"].lower()}. Clerk verification required.')
            elif 'freshness' in values and (date.today()-date.fromisoformat(doc['reviewed_at'][:10])).days > values['freshness']:
                warnings.append(f'S-01 · Recheck {name}. Verification is over {values["freshness"]} days old.')
        if stage >= 3:
            for key,label in [('pcm','PCM'),('entrance','Entrance')]:
                raw = a[key]
                if not raw:
                    if key=='pcm' or a['quota']=='COMEDK':
                        problems.append(f'R-07 · {label} score required.')
                    continue
                try:
                    n = score(raw)
                except ValueError as error:
                    problems.append(str(error))
                    continue
                if n<values.get('minimum',0) or n>values.get('maximum',10000) or len(raw.partition('.')[2])>values.get('precision',2):
                    problems.append(f'R-07 · {label} outside the programme range or precision.')
                if key=='pcm' and n<values.get('cutoff',0):
                    problems.append(f'R-08 · PCM {percent(n)} is below the {percent(values["cutoff"])} cut-off.')
            if a['fee']!='Paid':
                warnings.append('S-03 · Fee receipt pending or loan under review.')
        return dict(reasons=problems, warnings=warnings, versions=sorted(r['id'] for r in rules.values()), limits=values,
                    status=a['final'] if a['final']!='Pending' else 'Blocked' if problems else 'Ready')

    def decide(self, app, revision, action, target, rationale):
        require(self.rows("SELECT id FROM users WHERE id=? AND role='Officer' AND active",self.actor),'R-09 · Officer required.')
        a = self.record(app)
        require(a['revision']==revision and a['final']=='Pending','This record changed. Reload before deciding.')
        require(action in ('Approved','Rejected','Advanced'),'Invalid action.')
        result = self.screen(a, action, target, rationale)
        if result['reasons'] and not (action=='Rejected' and a['stage']==4 and rationale.strip()):
            action = 'Blocked'
        self.run('''INSERT INTO audit_logs(application,actor,from_stage,to_stage,result,reasons,warnings,rationale,versions,revision)
                    VALUES(?,?,?,?,?,?,?,?,?,?)''', app,self.actor,a['stage'],target if action=='Advanced' else a['stage'],
                 action,json.dumps(result['reasons']),json.dumps(result['warnings']),rationale.strip(),json.dumps(result['versions']),revision)
        return dict(result, decision=action)

    def upload(self, app, kind, encoded):
        data = base64.b64decode(encoded,validate=True)
        require(0<len(data)<=2*1024*1024,'Upload a file up to 2 MB.')
        mime = next((m for sig,m in [(b'%PDF-','application/pdf'),(b'\x89PNG\r\n\x1a\n','image/png'),(b'\xff\xd8\xff','image/jpeg')]
                     if data.startswith(sig)),None)
        require(mime,'Choose a PDF, PNG or JPEG file.')
        self.run('DELETE FROM documents WHERE application=? AND type=?',app,kind)
        self.run("INSERT INTO documents(application,type,content,mime,status) VALUES(?,?,?,?,'Uploaded')",app,kind,data,mime)
        self.event(DOCS[kind]+' uploaded',app)

    def verify(self, app, kind, status, note):
        require(status in ('Missing','Rejected','Verified'),'Invalid verification status.')
        data = mime = None
        if status!='Missing':
            doc = self.one('SELECT content,mime FROM documents WHERE application=? AND type=? AND content IS NOT NULL',app,kind)
            data,mime = doc['content'],doc['mime']
        self.run('DELETE FROM documents WHERE application=? AND type=?',app,kind)
        self.run('''INSERT INTO documents VALUES(?,?,?,?,?,?,datetime('now','localtime'),?)''',app,kind,data,mime,status,self.actor,note)
        self.event(f'{DOCS[kind]} marked {status}. {note}',app)

    def add_rule(self, programme, key, raw, start, end, replace=False):
        stage,rid,_ = RULES[key]
        value = score(raw) if key in ('cutoff','minimum','maximum') else int(raw)
        first,last = date.fromisoformat(start),date.fromisoformat(end)
        require(first<=last,'Check the validity dates.')
        if replace:
            self.run('''UPDATE rule_parameters SET valid_to=? WHERE programme=? AND key=? AND valid_from<? AND valid_to>=?''',
                     str(first-timedelta(days=1)),programme,key,start,start)
        return self.run('INSERT INTO rule_parameters(programme,stage,rule_id,key,value,valid_from,valid_to) VALUES(?,?,?,?,?,?,?)',
                        programme,stage,rid,key,value,start,end)

    def setup(self):
        self.db.executescript((ROOT/'database/schema.sql').read_text(encoding='utf-8'))
        with self.db:
            for p in range(1,4):
                for key,(s,r,v) in RULES.items():
                    self.run('INSERT INTO rule_parameters(programme,stage,rule_id,key,value,valid_from,valid_to) VALUES(?,?,?,?,?,?,?)',
                             p,s,r,key,v,'2026-06-01','2027-05-31')
                    if not '2026-06-01' <= date.today().isoformat() <= '2027-05-31':
                        start,end = ('2020-01-01','2026-05-31') if date.today().year<=2026 else ('2027-06-01','2099-12-31')
                        self.run('INSERT INTO rule_parameters(programme,stage,rule_id,key,value,valid_from,valid_to) VALUES(?,?,?,?,?,?,?)',p,s,r,key,v,start,end)
            for role,name in zip(STAFF,['Neha Patil','Arjun Rao','Priya Shah','Aditi Desai']):
                self.account(name,'admin' if role=='Administrator' else role.lower(),'Demo@123',role)
            self.seed()

    def seed(self):
        # Fictional examples follow the same transition procedure as live submissions.
        names = ['Ananya Kulkarni','Rohan Mehta','Isha Patil','Aditya Rao','Diya Shah','Kabir Nair','Sara Joshi',
                 'Aarav Desai','Nisha Kamble','Dev Kumar','Ayesha Khan','Vikram Shetty','Maya Naik','Ishaan Raj','Riya Singh','Vani Shah']
        for i,name in enumerate(names):
            app = 102+i
            stage = [2,3,4,1,3,2,4,1,3,2,4,1,2,3,4,1][i]
            owner = self.account(name,'applicant' if not i else 'demo'+str(app),'Demo@123','Applicant')
            self.run('INSERT INTO applicants(id,user_id,name,phone,programme,quota) VALUES(?,?,?,?,?,?)',
                     app,owner,name,str(9000000000+app),[1,1,2,3][i%4],['Govt','Management','COMEDK'][i%3])
            def advance(action='Advanced'):
                self.actor=2
                a=self.record(app)
                self.decide(app,a['revision'],action,a['stage']+1,'Sample screening decision')
            if stage>1:
                advance()
                self.actor=1
                for k in DOCS:
                    if i in (0,9) and k==1:
                        continue
                    self.upload(app,k,base64.b64encode((ROOT/'static/sample.pdf').read_bytes()))
                    if i not in (0,12):
                        self.verify(app,k,'Verified','Demo copy checked')
                if i==0:
                    advance()
            if stage>2:
                advance()
                self.actor=2
                self.run("UPDATE applicants SET pcm=?,entrance=?,fee=? WHERE id=?", '44.99' if i==1 else '45.00' if i==4 else '78.50',
                         None if i==8 else '81.00', 'Paid' if stage==4 else 'Pending',app)
            if stage>3:
                advance()
                if i in (6,10,14):
                    advance('Rejected' if i==10 else 'Approved')
        self.actor=0
