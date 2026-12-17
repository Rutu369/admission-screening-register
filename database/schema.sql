PRAGMA foreign_keys=ON;
CREATE TABLE users(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL CHECK(length(trim(name))>0),
 login TEXT UNIQUE NOT NULL COLLATE NOCASE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('Applicant','Clerk','Officer','Management','Administrator')),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))
);
CREATE TABLE programmes(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE,active INTEGER DEFAULT 1 NOT NULL CHECK(active IN(0,1)));
INSERT INTO programmes(name) VALUES ('BCA'),('B.Sc. Computer Science'),('B.Com.');
CREATE TABLE stages(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE);
INSERT INTO stages VALUES(1,'Registration'),(2,'Document Verification'),(3,'Eligibility'),(4,'Final Decision');
CREATE TABLE document_types(id INTEGER PRIMARY KEY,name TEXT NOT NULL UNIQUE);
INSERT INTO document_types VALUES(1,'Marksheet'),(2,'ID proof');

-- Scores are kept as validated decimal strings, so 45.001 cannot be rounded on insert.
CREATE TABLE applicants(
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL REFERENCES users,
 name TEXT NOT NULL CONSTRAINT R02_name CHECK(length(trim(name))>0),
 phone TEXT NOT NULL CONSTRAINT R02_phone CHECK(length(phone)=10 AND phone NOT GLOB '*[^0-9]*'),
 email TEXT NOT NULL DEFAULT '', alternate TEXT NOT NULL DEFAULT '',
 programme INTEGER NOT NULL REFERENCES programmes, quota TEXT NOT NULL CHECK(quota IN ('Govt','COMEDK','Management')),
 stage INTEGER NOT NULL DEFAULT 1 REFERENCES stages, final TEXT NOT NULL DEFAULT 'Pending' CHECK(final IN ('Pending','Approved','Rejected')),
 pcm TEXT, entrance TEXT, fee TEXT NOT NULL DEFAULT 'Pending' CHECK(fee IN ('Pending','Paid','Loan review')),
 revision INTEGER NOT NULL DEFAULT 0,
 CONSTRAINT R07_pcm CHECK(pcm IS NULL OR (pcm GLOB '[0-9]*' AND pcm NOT GLOB '*[^0-9.]*' AND pcm NOT GLOB '*.*.*'
 AND (instr(pcm,'.')=0 OR length(pcm)-instr(pcm,'.') BETWEEN 1 AND 2) AND CAST(pcm AS REAL) BETWEEN 0 AND 100)),
 CONSTRAINT R07_entrance CHECK(entrance IS NULL OR (entrance GLOB '[0-9]*' AND entrance NOT GLOB '*[^0-9.]*' AND entrance NOT GLOB '*.*.*'
 AND (instr(entrance,'.')=0 OR length(entrance)-instr(entrance,'.') BETWEEN 1 AND 2) AND CAST(entrance AS REAL) BETWEEN 0 AND 100))
);
CREATE INDEX by_stage ON applicants(stage,final);
CREATE TABLE documents(
 application INTEGER REFERENCES applicants NOT NULL, type INTEGER REFERENCES document_types NOT NULL,
 content BLOB, mime TEXT, status TEXT NOT NULL CHECK(status IN ('Missing','Uploaded','Verified','Rejected')),
 reviewer INTEGER REFERENCES users, reviewed_at TEXT, note TEXT NOT NULL DEFAULT '',
 PRIMARY KEY(application,type),
 CHECK((status='Missing' AND content IS NULL) OR (status!='Missing' AND content IS NOT NULL AND length(content)>0)),
 CHECK(status='Uploaded' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL AND datetime(reviewed_at) IS NOT NULL))
);
-- Integer values for percentages are in hundredths of a percentage point.
CREATE TABLE rule_parameters(
 id INTEGER PRIMARY KEY, programme INTEGER NOT NULL REFERENCES programmes,
 stage INTEGER NOT NULL REFERENCES stages, rule_id TEXT NOT NULL, key TEXT NOT NULL,
 value INTEGER NOT NULL CHECK(typeof(value)='integer'), valid_from TEXT NOT NULL, valid_to TEXT NOT NULL,
 CHECK(date(valid_from) IS valid_from AND date(valid_to) IS valid_to AND valid_from<=valid_to),
 CHECK((key='required' AND stage=2 AND rule_id='R-05' AND value IN (1,2,3))
 OR (key='freshness' AND stage=2 AND rule_id='S-01' AND value BETWEEN 0 AND 365)
 OR (key='cutoff' AND stage=3 AND rule_id='R-08' AND value BETWEEN 0 AND 10000)
 OR (key IN ('minimum','maximum') AND stage=3 AND rule_id='R-07' AND value BETWEEN 0 AND 10000)
 OR (key='precision' AND stage=3 AND rule_id='R-07' AND value BETWEEN 0 AND 2))
);
CREATE INDEX rule_scope ON rule_parameters(programme,key,valid_from,valid_to);
CREATE TRIGGER no_overlap BEFORE INSERT ON rule_parameters BEGIN
 SELECT RAISE(ABORT,'Overlapping rule dates') WHERE EXISTS(SELECT 1 FROM rule_parameters
 WHERE programme=new.programme AND key=new.key AND new.valid_from<=valid_to AND new.valid_to>=valid_from);
END;
CREATE TRIGGER preserve_rule BEFORE UPDATE ON rule_parameters BEGIN
 SELECT RAISE(ABORT,'Keep historical rule versions') WHERE new.id!=old.id OR new.programme!=old.programme OR new.key!=old.key
 OR new.value!=old.value OR new.valid_from!=old.valid_from OR new.valid_to>=old.valid_to OR new.valid_to<date('now','localtime','-1 day');
END;
CREATE TRIGGER keep_rule BEFORE DELETE ON rule_parameters BEGIN SELECT RAISE(ABORT,'Keep rule history'); END;
CREATE VIEW active_rules AS SELECT * FROM rule_parameters WHERE date('now','localtime') BETWEEN valid_from AND valid_to;
CREATE VIEW limits_today AS SELECT programme,
 max(CASE WHEN key='required' THEN value END) required,
 max(CASE WHEN key='freshness' THEN value END) freshness,
 max(CASE WHEN key='cutoff' THEN value END) cutoff,
 max(CASE WHEN key='minimum' THEN value END) low,
 max(CASE WHEN key='maximum' THEN value END) high,
 max(CASE WHEN key='precision' THEN value END) places
 FROM active_rules GROUP BY programme;
CREATE TABLE audit_logs(
 id INTEGER PRIMARY KEY, application INTEGER NOT NULL REFERENCES applicants, actor INTEGER NOT NULL REFERENCES users,
 from_stage INTEGER NOT NULL REFERENCES stages,to_stage INTEGER NOT NULL REFERENCES stages,
 result TEXT NOT NULL CHECK(result IN ('Advanced','Blocked','Approved','Rejected')),
 reasons TEXT NOT NULL,warnings TEXT NOT NULL,rationale TEXT NOT NULL,versions TEXT NOT NULL,
 revision INTEGER NOT NULL, time TEXT NOT NULL DEFAULT(datetime('now','localtime')),
 CONSTRAINT R10_reason CHECK(result NOT IN ('Approved','Rejected') OR length(trim(rationale,char(9)||char(10)||char(13)||' '))>0)
);
CREATE TABLE events(id INTEGER PRIMARY KEY, actor INTEGER NOT NULL REFERENCES users, application INTEGER REFERENCES applicants,
 detail TEXT NOT NULL,time TEXT DEFAULT(datetime('now','localtime')));
CREATE TRIGGER immutable_log BEFORE UPDATE ON audit_logs BEGIN SELECT RAISE(ABORT,'Immutable decision'); END;
CREATE TRIGGER keep_log BEFORE DELETE ON audit_logs BEGIN SELECT RAISE(ABORT,'Immutable decision'); END;
CREATE TRIGGER register_only BEFORE INSERT ON applicants BEGIN
 SELECT RAISE(ABORT,'R-04 Start at registration') WHERE new.stage<>1 OR new.final<>'Pending';
 SELECT RAISE(ABORT,'R-03 Inactive programme') WHERE NOT EXISTS(SELECT 1 FROM programmes WHERE id=new.programme AND active);
 SELECT RAISE(ABORT,'R-09 Invalid owner') WHERE NOT EXISTS(SELECT 1 FROM users WHERE id=new.user_id AND role='Applicant');
END;
CREATE TRIGGER profile_guard BEFORE UPDATE OF name,phone,programme,email,alternate,quota,user_id,id ON applicants BEGIN
 SELECT RAISE(ABORT,'R-09 Profile locked') WHERE old.stage<>1 OR old.id<>new.id OR old.user_id<>new.user_id OR NOT EXISTS(
 SELECT 1 FROM users WHERE id=current_actor() AND active AND (role='Clerk' OR id=old.user_id));
 SELECT RAISE(ABORT,'R-03 Inactive programme') WHERE NOT EXISTS(SELECT 1 FROM programmes WHERE id=new.programme AND active);
END;
-- BEGIN review permissions
CREATE TRIGGER marks_guard BEFORE UPDATE OF pcm,entrance,fee ON applicants BEGIN
 SELECT RAISE(ABORT,'R-09 Marks locked') WHERE NOT EXISTS(
 SELECT 1 FROM users WHERE id=current_actor() AND active AND (
 (old.stage=3 AND role IN ('Officer','Clerk')) OR
 (old.stage IN (1,2) AND new.fee=old.fee AND (id=old.user_id OR role='Clerk')
 AND NOT EXISTS(SELECT 1 FROM documents WHERE application=old.id AND type=1 AND status='Verified'))));
END;
-- A document change is an atomic delete + insert. The server never permits edits after clearance.
CREATE TRIGGER document_insert BEFORE INSERT ON documents BEGIN
 SELECT RAISE(ABORT,'R-09 Document access denied') WHERE NOT EXISTS(
 SELECT 1 FROM applicants a JOIN users u ON u.id=current_actor() AND u.active WHERE a.id=new.application AND a.stage IN(1,2)
 AND ((new.status='Uploaded' AND (u.id=a.user_id OR u.role='Clerk') AND new.reviewer IS NULL)
 OR (u.role='Clerk' AND new.reviewer=u.id)));
END;
-- END review permissions
CREATE TRIGGER document_update BEFORE UPDATE ON documents BEGIN SELECT RAISE(ABORT,'Use document replacement'); END;
CREATE TRIGGER document_remove BEFORE DELETE ON documents BEGIN
 SELECT RAISE(ABORT,'R-09 Document locked') WHERE NOT EXISTS(SELECT 1 FROM applicants a JOIN users u ON u.id=current_actor()
 WHERE a.id=old.application AND a.stage<=2 AND u.active AND (u.role='Clerk' OR (a.user_id=u.id AND old.status!='Verified')));
END;
CREATE TRIGGER stage_guard BEFORE UPDATE OF stage,final ON applicants BEGIN
 SELECT RAISE(ABORT,'R-04 Use an audited sequential decision') WHERE NOT EXISTS(
 SELECT 1 FROM audit_logs l WHERE l.application=old.id AND l.from_stage=old.stage AND l.to_stage=new.stage AND l.revision=old.revision
 AND ((l.result='Advanced' AND new.final='Pending') OR l.result=new.final));
END;
-- A single INSERT is the decision procedure. Independent SQL checks also protect direct writes.
CREATE TRIGGER check_decision BEFORE INSERT ON audit_logs BEGIN
 SELECT RAISE(ABORT,'R-09 Officer required') WHERE NOT EXISTS(SELECT 1 FROM users WHERE id=new.actor AND id=current_actor() AND role='Officer' AND active);
 SELECT RAISE(ABORT,'R-04 Invalid or stale transition') WHERE NOT EXISTS(
 SELECT 1 FROM applicants WHERE id=new.application AND stage=new.from_stage AND revision=new.revision AND final='Pending'
 AND ((new.result='Advanced' AND stage<4 AND new.to_stage=stage+1)
 OR (new.to_stage=stage AND (new.result='Blocked' OR (stage=4 AND new.result IN ('Approved','Rejected'))))));
 SELECT RAISE(ABORT,'R-03 Invalid programme') WHERE new.result IN ('Advanced','Approved') AND NOT EXISTS(
 SELECT 1 FROM applicants a JOIN programmes p ON p.id=a.programme AND p.active WHERE a.id=new.application);
 SELECT RAISE(ABORT,'R-05/R-06 Missing or unverified documents or configuration') WHERE new.from_stage>=2 AND new.result IN ('Advanced','Approved')
 AND NOT EXISTS(SELECT 1 FROM applicants a JOIN limits_today r ON r.programme=a.programme WHERE a.id=new.application
 AND r.required IS NOT NULL AND r.freshness IS NOT NULL AND NOT EXISTS(
 SELECT 1 FROM document_types t WHERE (t.id & r.required)>0 AND NOT EXISTS(
 SELECT 1 FROM documents d WHERE d.application=a.id AND d.type=t.id AND d.status='Verified')));
 SELECT RAISE(ABORT,'R-07/R-08 Invalid score, cutoff or configuration') WHERE new.from_stage>=3 AND new.result IN ('Approved','Advanced')
 AND NOT EXISTS(SELECT 1 FROM applicants a JOIN limits_today r ON r.programme=a.programme WHERE a.id=new.application
 AND round(CAST(pcm AS REAL)*100) BETWEEN r.low AND r.high AND round(CAST(pcm AS REAL)*100)>=r.cutoff
 AND (instr(pcm,'.')=0 OR length(pcm)-instr(pcm,'.')<=r.places)
 AND (entrance IS NULL OR (round(CAST(entrance AS REAL)*100) BETWEEN r.low AND r.high AND (instr(entrance,'.')=0 OR length(entrance)-instr(entrance,'.')<=r.places)))
 AND (quota!='COMEDK' OR entrance IS NOT NULL));
END;
CREATE TRIGGER apply_decision AFTER INSERT ON audit_logs WHEN new.result<>'Blocked' BEGIN
 UPDATE applicants SET stage=new.to_stage,final=CASE WHEN new.result='Advanced' THEN 'Pending' ELSE new.result END,
 revision=revision+1 WHERE id=new.application;
END;

PRAGMA user_version=1;
