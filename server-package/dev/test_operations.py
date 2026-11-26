import json,sqlite3,tempfile,unittest,zipfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
from contextlib import closing
from operations import make_backup,verify_backup,prune_backups,report_error
from monitor import Monitor,health_issues

class OperationsTests(unittest.TestCase):
    def test_live_sqlite_snapshot_and_restore_drill_excludes_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);runtime=root/'runtime';runtime.mkdir();code=root/'code';code.mkdir()
            (code/'bot.py').write_text('# code',encoding='utf8')
            (runtime/'token.dpapi').write_text('SECRET_TOKEN')
            db=sqlite3.connect(runtime/'companies.sqlite3');db.execute('PRAGMA journal_mode=WAL');db.execute('CREATE TABLE sample(value)');db.execute('INSERT INTO sample VALUES (42)');db.commit()
            engine=root/'private-engine';engine.mkdir();(engine/'template.docx').write_bytes(b'PRIVATE_TEMPLATE')
            original=root/'numbering.sqlite3'
            with closing(sqlite3.connect(original)) as numbering:numbering.execute('CREATE TABLE counters(company,kind,year,last_number)');numbering.execute("INSERT INTO counters VALUES ('1','regular',2026,123)");numbering.commit()
            (runtime/'special-config.json').write_text(json.dumps({'db_path':str(original),'engine_root':str(engine)}))
            archive=make_backup(runtime,code);manifest=verify_backup(archive)
            self.assertEqual(json.loads((runtime/'backup-status.json').read_text())['file'],archive.name)
            with zipfile.ZipFile(archive) as backup:
                self.assertNotIn('runtime/token.dpapi',backup.namelist())
                self.assertEqual(backup.read('runtime/special-engine/template.docx'),b'PRIVATE_TEMPLATE')
                for member,count in [('runtime/companies.sqlite3',42),('runtime/special-numbering.sqlite3',123)]:
                    restored=root/Path(member).name;restored.write_bytes(backup.read(member))
                    with closing(sqlite3.connect(restored)) as check:
                        self.assertEqual(check.execute('PRAGMA quick_check').fetchone()[0],'ok')
                        query='SELECT value FROM sample' if count==42 else 'SELECT last_number FROM counters'
                        self.assertEqual(check.execute(query).fetchone()[0],count)
            self.assertIn('code/bot.py',manifest['files']);db.close()

    def test_retention_latest_24_plus_seven_days_and_other_files_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);base=datetime(2026,10,16,tzinfo=timezone.utc)
            for i in range(24*10):(folder/('ihujjat-'+(base-timedelta(hours=i)).strftime('%Y%m%dT%H%M%S%fZ')+'.zip')).touch()
            (folder/'keep.zip').touch();prune_backups(folder,base)
            snapshots=list(folder.glob('ihujjat-*.zip'))
            self.assertLessEqual(len(snapshots),31)
            self.assertEqual(len({p.name[8:16] for p in snapshots}),7)
            self.assertTrue((folder/'keep.zip').exists())

    def test_logging_never_contains_raw_exception_or_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            report_error(tmp,'network',RuntimeError('https://api.telegram.org/botSECRET_TOKEN/ user document'))
            text=(Path(tmp)/'events.jsonl').read_text()
            self.assertNotIn('SECRET_TOKEN',text);self.assertNotIn('user document',text)
            self.assertEqual(json.loads(text)['error_type'],'RuntimeError')

    def test_incident_debounce_and_one_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            sent=[];monitor=Monitor(tmp,tmp,notify=lambda text:sent.append(text) or True)
            for _ in range(5):monitor.reconcile({'bot':'Stopped'})
            self.assertEqual(len(sent),1)
            monitor.reconcile({});monitor.reconcile({});self.assertEqual(len(sent),2)

    def test_no_alerts_without_config_and_health_reports_stale_poll(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);monitor=Monitor(folder,folder)
            self.assertFalse(monitor.send('test'))
            issues=health_issues(folder,fetch=lambda url:True)
            self.assertIn('bot',issues);self.assertIn('tunnel',issues);self.assertNotIn('miniapp',issues)
