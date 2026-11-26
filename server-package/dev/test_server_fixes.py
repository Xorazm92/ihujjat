import http.client,os,sqlite3,tempfile,unittest
from pathlib import Path
from unittest import mock
import bot as B
from companies import CompanyStore
from monitor import health_issues

class Monitor(unittest.TestCase):
    def issues(self,url):
        with tempfile.TemporaryDirectory() as folder,mock.patch.dict(os.environ,{'PUBLIC_URL':url}):
            return health_issues(Path(folder),fetch=lambda u:True)
    def test_fixed_domain_is_accepted(self):self.assertNotIn('tunnel',self.issues('https://ihujjat.example.uz/'))
    def test_plain_http_is_rejected(self):self.assertIn('tunnel',self.issues('http://ihujjat.example.uz'))
    def test_bot_only_skips_public_check(self):self.assertNotIn('tunnel',self.issues(''))

class Polling(unittest.TestCase):
    def survive(self,error):
        with tempfile.TemporaryDirectory() as folder:
            bot=B.Bot('1:x',CompanyStore(Path(folder)/'c.sqlite3'));calls=[]
            def api(method,**payload):
                if method=='getMe':return {'username':'x','id':1}
                if method=='getWebhookInfo':return {}
                if method=='getUpdates':
                    calls.append(1)
                    if len(calls)==1:raise error
                    raise KeyboardInterrupt
                return {}
            bot.api=api
            with mock.patch.object(B.time,'sleep'),self.assertRaises(KeyboardInterrupt):bot.run()
            bot.companies.db.close()
        self.assertEqual(len(calls),2)
    def test_dropped_connection(self):self.survive(http.client.RemoteDisconnected('x'))
    def test_reset(self):self.survive(ConnectionResetError('x'))
    def test_telegram_refusal(self):self.survive(RuntimeError('x'))
    def test_busy_database(self):self.survive(sqlite3.OperationalError('database is locked'))

class Database(unittest.TestCase):
    def test_wal(self):
        with tempfile.TemporaryDirectory() as folder:
            store=CompanyStore(Path(folder)/'c.sqlite3')
            self.assertEqual(store.db.execute('PRAGMA journal_mode').fetchone()[0],'wal');store.db.close()
