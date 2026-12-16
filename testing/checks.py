"""Gate 3 evidence. Run python testing/checks.py from the project directory."""
import sys
import unittest
import sqlite3
from pathlib import Path
from time import perf_counter
from datetime import date, timedelta

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Register, profile, score, correct
from app import handle, search, history

TEMPLATE=Register(':memory:')
TEMPLATE.setup()


class Gate3(unittest.TestCase):
    def setUp(self):
        self.r=Register(':memory:')
        TEMPLATE.db.backup(self.r.db)
        self.r.actor=2
        self.officer={'id':2,'role':'Officer'}
        self.clerk={'id':1,'role':'Clerk'}
        self.addCleanup(self.r.db.close)

    def direct(self, app, stage, target, action='Advanced', text='Reviewed'):
        r=self.r
        r.run('''INSERT INTO audit_logs(application,actor,from_stage,to_stage,result,reasons,warnings,rationale,versions,revision)
              VALUES(?,?,?,?,?,'[]','[]',?,'[]',?)''',app,r.actor,stage,target,action,text,r.record(app)['revision'])

    def test_A1_engine1_database_bypass_B1(self):
        r=self.r
        sql="UPDATE applicants SET pcm='100.01' WHERE id=103"
        try:
            r.run(sql)
        except sqlite3.IntegrityError as e:
            self.assertIn('R07_pcm',str(e))
            print('B1 direct SQL:',sql,'\n  SQLite refused:',e)
        else:
            self.fail('Database accepted invalid marks')
        self.assertEqual(r.record(103)['pcm'],'44.99')
        with self.assertRaisesRegex(sqlite3.IntegrityError,'R-04'):
            r.run('UPDATE applicants SET stage=4 WHERE id=102')
        with self.assertRaisesRegex(sqlite3.IntegrityError,'R-05'):
            self.direct(102,2,3)
        with self.assertRaisesRegex(sqlite3.IntegrityError,'R-07'):
            self.direct(103,3,4)
        self.assertEqual(r.record(102)['stage'],2)

    def test_A1_overlap_and_missing_configuration(self):
        r=self.r
        with self.assertRaisesRegex(sqlite3.IntegrityError,'Overlapping'):
            r.add_rule(1,'cutoff','50','2026-06-10','2027-04-30')
        # Simulate a configuration outage in the isolated copy.
        r.run('DROP TRIGGER keep_rule')
        r.run("DELETE FROM rule_parameters WHERE key='cutoff'")
        self.assertTrue(any('No active cutoff' in x for x in r.screen(r.record(106))['reasons']))
        with self.assertRaises(sqlite3.IntegrityError):
            self.direct(106,3,4)

    def test_A2_engine2_boundaries_and_warnings(self):
        r=self.r
        for raw,expected in [('44.99','Blocked'),('45.00','Ready'),('45.01','Ready'),('100','Ready')]:
            r.run('UPDATE applicants SET pcm=? WHERE id=106',raw)
            outcome=r.screen(r.record(106))
            self.assertEqual(outcome['status'],expected)
            self.assertTrue(outcome['warnings'])
        for raw in ('-1','100.01','45.000','1e1','NaN','12.',''):
            with self.assertRaises(ValueError):
                score(raw)
            with self.assertRaises(sqlite3.IntegrityError):
                r.run('UPDATE applicants SET pcm=? WHERE id=106',raw)

    def test_A2_all_named_failures_B2(self):
        r=self.r
        expected={102:['R-05','R-06'],103:['R-08'],110:['R-07'],111:['R-05'],114:['R-06','R-06']}
        for app,ids in expected.items():
            reasons=r.screen(r.record(app))['reasons']
            self.assertCountEqual([s[:4] for s in reasons],ids)
            self.assertEqual(len(set(reasons)),len(ids))
            if app==102:
                self.assertIn('Marksheet',reasons[0])
                self.assertIn('ID proof',reasons[1])
                print('B2 A102:',*reasons,sep='\n  ')
        self.assertEqual({a['id'] for a in search(r,{'status':'Blocked'})},set(expected))
        print('Reason completeness: 5/5 blocked fixtures (100%), including both documents unverified.')

    def test_A2_change_rule_without_code(self):
        r=self.r
        self.assertEqual(r.screen(r.record(106))['status'],'Ready')
        r.add_rule(1,'cutoff','50',str(date.today()),str(date.today()+timedelta(days=1)),True)
        self.assertEqual(r.screen(r.record(106))['status'],'Blocked')
        with self.assertRaises(sqlite3.IntegrityError):
            self.direct(106,3,4)

    def test_A3_engine3_auth_and_permissions(self):
        r=self.r
        stored=r.one('SELECT password_hash FROM users WHERE id=2')['password_hash']
        self.assertTrue(correct('Demo@123',stored))
        self.assertFalse(correct('wrong',stored))
        user={'role':'Applicant','id':r.record(102)['user_id']}
        self.assertEqual(handle(r,user,dict(action='detail',id=102))['a']['id'],102)
        for action in ['admin','audit','list','backup','role','reports','verify','decide']:
            with self.assertRaises(PermissionError):
                handle(r,user,dict(action=action,id=102,revision=1))
        with self.assertRaises(PermissionError):
            handle(r,user,dict(action='detail',id=103))
        with self.assertRaises(PermissionError):
            handle(r,self.clerk,dict(action='decide',id=102,revision=1))

    def test_A4_interface_contract_and_atomic_audit(self):
        r=self.r
        request=dict(action='decide',id=102,revision=1,result='Advanced',target=3,rationale='Attempt')
        result=handle(r,self.officer,request)
        self.assertEqual((result['decision'],len(result['reasons']),r.record(102)['stage']),('Blocked',2,2))
        self.assertEqual(history(r,102)[0]['result'],'Blocked')
        request.update(id=106,revision=2,target=4)
        self.assertEqual(handle(r,self.officer,request)['decision'],'Advanced')
        with self.assertRaises(ValueError):
            handle(r,self.officer,request)
        request.update(result='Approved',revision=3,rationale='  ')
        self.assertEqual(handle(r,self.officer,request)['decision'],'Blocked')
        request.update(rationale='All criteria met')
        handle(r,self.officer,request)
        self.assertEqual(r.record(106)['final'],'Approved')
        self.assertEqual(history(r,106)[0]['rationale'],'All criteria met')
        self.assertNotEqual(history(r,106)[0]['versions'],'[]')
        with self.assertRaises(sqlite3.IntegrityError):
            r.run('DELETE FROM audit_logs')

    def test_A6_enforcement_depth(self):
        r=self.r
        a=r.record(102)
        def rejects(number, logic, sql):
            with self.subTest(rule=number):
                self.assertTrue(logic())
                with self.assertRaises(sqlite3.IntegrityError):
                    sql()
        def fails(fn):
            try:
                fn()
            except (ValueError,PermissionError):
                return True
            return False
        def rule(app,code,**kw):
            return any(msg.startswith(code) for msg in r.screen(app,**kw)['reasons'])
        rejects(1,lambda:rule(dict(a,id=None),'R-01'),lambda:r.run('INSERT INTO applicants SELECT * FROM applicants WHERE id=105'))
        r.actor=1
        rejects(2,lambda:fails(lambda:profile(dict(a,name=''))),lambda:r.run("UPDATE applicants SET name='' WHERE id=105"))
        r.actor=1
        rejects(3,lambda:rule(dict(a,active=0),'R-03'),lambda:r.run('UPDATE applicants SET programme=999 WHERE id=105'))
        r.actor=2
        rejects(4,lambda:rule(a,'R-04',action='Advanced',target=4),lambda:self.direct(102,2,4))
        rejects(5,lambda:rule(r.record(111),'R-05'),lambda:self.direct(111,2,3))
        rejects(6,lambda:rule(r.record(114),'R-06'),lambda:self.direct(114,2,3))
        rejects(7,lambda:fails(lambda:score('45.001')),lambda:r.run("UPDATE applicants SET pcm='45.001' WHERE id=106"))
        rejects(8,lambda:rule(r.record(103),'R-08'),lambda:self.direct(103,3,4))
        r.actor=1
        rejects(9,lambda:fails(lambda:r.decide(106,2,'Advanced',4,'')),lambda:self.direct(106,3,4))
        r.actor=2
        rejects(10,lambda:rule(r.record(104),'R-10',action='Approved'),lambda:self.direct(104,4,4,'Approved',' '))
        print('Enforcement depth: 10 paired probes for R-01 through R-10. Count only passing subtests.')

    def test_A6_search_and_screen_speed(self):
        r=self.r
        for i in range(984):
            uid=r.run("INSERT INTO users(name,login,password_hash,role) VALUES('Test',?,'disabled','Applicant')",'test'+str(i))
            r.run("INSERT INTO applicants(user_id,name,phone,programme,quota) VALUES(?,'Test','9999999999',1,'Govt')",uid)
        times=[]
        for _ in range(5):
            start=perf_counter()
            rows=search(r,{})
            times.append(perf_counter()-start)
            self.assertEqual(len(rows),1000)
        self.assertEqual(search(r,{'q':'A102'})[0]['name'],'Ananya Kulkarni')
        self.assertEqual(len(search(r,{'q':'9000000102'})),1)
        print('Search + screen 1,000 rows, 5 runs in memory, seconds:',*[round(t,4) for t in times])
        self.assertLess(max(times),3)


if __name__=='__main__':
    unittest.main(verbosity=2)
