import json,unittest,time
import os,sqlite3,tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
from test_bot import FakeBot
from privacy import Privacy
from retention import maintain

CONFIG={'enabled':True,'operator_name':'Test Operator','contact':'@TestContact','retention_days':90}
class PrivacyTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.privacy=Privacy(self.b,dict(CONFIG))
    def accept(self,user=1):
        self.b.message('/start',chat=user)
        nonce=self.b.privacy.sessions[user]['nonce'];self.b.callback('privacy:accept:'+nonce,chat=user)
    def test_consent_before_wallet_and_no_sensitive_onboarding(self):
        self.b.message('/start');self.assertFalse(self.b.billing.has_wallet(1))
        self.assertIn('rozilik',str(self.b.calls).lower());self.accept();self.assertTrue(self.b.billing.has_wallet(1))
        self.assertTrue(self.b.privacy.valid(1));row=self.b.companies.db.execute('SELECT version,digest FROM privacy_consents').fetchone()
        self.assertEqual(row,(self.b.privacy.version,self.b.privacy.digest))
        self.assertTrue(self.b.companies.db.execute('SELECT privacy_text FROM privacy_documents').fetchone())
    def test_decline_and_forged_or_other_user_accept_fail_closed(self):
        self.b.message('/start');nonce=self.b.privacy.sessions[1]['nonce']
        self.b.callback('privacy:accept:'+nonce,chat=2);self.assertFalse(self.b.privacy.valid(2))
        self.b.callback('privacy:decline');self.assertFalse(self.b.privacy.valid(1));self.assertFalse(self.b.billing.has_wallet(1))
    def test_policy_change_requires_new_consent(self):
        self.accept();self.b.privacy=Privacy(self.b,dict(CONFIG,contact='@Changed'))
        self.assertFalse(self.b.privacy.valid(1))
        self.b.callback('companies');self.assertIn('rozilik',self.b.calls[-1][1]['text'].lower())
    def test_withdraw_stops_mini_and_queues_manual_request(self):
        self.accept();opened=self.b.mini.bootstrap(1)
        self.b.message('/withdraw');s=self.b.privacy.sessions[1];self.b.callback('privacy:confirm:'+s['nonce'])
        self.assertFalse(self.b.privacy.valid(1))
        with self.assertRaises(PermissionError):self.b.mini.bootstrap(1)
        with self.assertRaises(PermissionError):self.b.mini.create(1)
        state,payload,_,_=self.b.mini.row(1,opened['request_id']);self.assertEqual(state,'failed');self.assertEqual(json.loads(payload),{})
        self.assertEqual(self.b.companies.db.execute("SELECT COUNT(*) FROM privacy_requests WHERE owner=1 AND state='pending'").fetchone()[0],1)
    def test_deletion_request_requires_confirmation_and_other_users_not_erased(self):
        self.accept();record=self.b.archive_store.create(2,'other','Other','1','file.docx',b'OTHER',{},{});
        self.b.message('/delete_data');self.assertEqual(self.b.companies.db.execute('SELECT COUNT(*) FROM privacy_requests').fetchone()[0],0)
        nonce=self.b.privacy.sessions[1]['nonce'];self.b.callback('privacy:confirm:'+nonce)
        self.assertIsNotNone(self.b.archive_store.row(record['seq'],2))
        self.assertTrue(self.b.companies.db.execute("SELECT 1 FROM privacy_requests WHERE kind='delete'").fetchone())
    def test_retention_erases_old_content_and_hides_redownload_without_touching_channel(self):
        self.accept();db=self.b.companies.db
        old=self.b.archive_store.create(1,'old','Title','1','doc.docx',b'SECRET',{'name':'PERSON'},{'name':'FIRM'})
        recent=self.b.archive_store.create(1,'recent','Title','1','doc.docx',b'NEW',{},{});
        stamp=(datetime.now(timezone.utc)-timedelta(days=91)).isoformat()
        with db:db.execute('UPDATE generated_documents SET created_at=?,channel_id=-100123,message_id=99 WHERE seq=?',(stamp,old['seq']))
        self.assertEqual(maintain(self.b,dry_run=True)['expired'],1);self.assertIsNotNone(self.b.archive_store.row(old['seq']))
        self.assertEqual(maintain(self.b)['expired'],1);self.assertIsNone(self.b.archive_store.row(old['seq']))
        self.assertIsNotNone(self.b.archive_store.row(recent['seq']))
        row=db.execute('SELECT docx,answers,firm,file_id,channel_id,message_id FROM generated_documents WHERE seq=?',(old['seq'],)).fetchone()
        self.assertEqual(row,(b'','{}','{}',None,-100123,99))
        self.assertEqual(len(self.b.archive_store.owned(1)),1)
    def test_documents_fit_telegram_and_public_view_does_not_accept(self):
        for kind in ['terms','privacy']:self.assertLess(len(self.b.privacy.document(kind)),4096)
        self.b.message('/privacy');self.assertFalse(self.b.privacy.valid(1));self.assertFalse(self.b.billing.has_wallet(1))
    def test_admin_requests_are_owner_only(self):
        self.b.accounts.set_owner(1);self.b.privacy.request(2,'delete')
        self.b.callback('privacy:requests',chat=2);self.assertIn('Faqat owner',self.b.calls[-1][1]['text'])
        self.b.callback('privacy:requests');self.assertIn('Foydalanuvchi: 2',self.b.calls[-1][1]['text'])
    def test_broadcast_skips_unconsented_account(self):
        self.b.accounts.set_owner(1)
        with self.b.companies.db:
            self.b.companies.db.execute("INSERT INTO broadcasts VALUES ('job',1,'Notice')")
            self.b.companies.db.execute("INSERT INTO broadcast_recipients VALUES ('job',2,'pending')")
        self.b.calls.clear();self.b.broadcast.process()
        self.assertFalse(self.b.calls)
        self.assertEqual(self.b.companies.db.execute('SELECT state FROM broadcast_recipients').fetchone()[0],'cancelled')
    def test_special_retention_is_scoped_and_never_rewinds_counters(self):
        self.accept()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);output=root/'special-generated';output.mkdir();file=output/'own.docx';file.write_bytes(b'PERSONAL')
            path=root/'shared.sqlite3';legacy=sqlite3.connect(path)
            legacy.executescript("CREATE TABLE contracts(id TEXT PRIMARY KEY,data TEXT,path TEXT); CREATE TABLE counters(last_number INTEGER); INSERT INTO counters VALUES(456);")
            legacy.execute('INSERT INTO contracts VALUES (?,?,?)',('unified_special_test','PERSONAL',str(file)))
            legacy.execute('INSERT INTO contracts VALUES (?,?,?)',('other-bot','KEEP','other.docx'));legacy.commit();legacy.close()
            (root/'special-config.json').write_text(json.dumps({'db_path':str(path)}))
            row=self.b.archive_store.create(1,'special:test','Special','sp_r_1','a.docx',b'PERSONAL',{},{});
            with self.b.companies.db:self.b.companies.db.execute('UPDATE generated_documents SET created_at=? WHERE seq=?',((datetime.now(timezone.utc)-timedelta(days=91)).isoformat(),row['seq']))
            with patch.dict(os.environ,BOT_RUNTIME_DIR=str(root)):maintain(self.b)
            self.assertFalse(file.exists());legacy=sqlite3.connect(path)
            self.assertEqual(legacy.execute("SELECT data,path FROM contracts WHERE id='unified_special_test'").fetchone(),('{}',''))
            self.assertEqual(legacy.execute("SELECT data FROM contracts WHERE id='other-bot'").fetchone()[0],'KEEP')
            self.assertEqual(legacy.execute('SELECT last_number FROM counters').fetchone()[0],456);legacy.close()
