import unittest
from billing import InsufficientFunds
from test_bot import FakeBot

class BillingTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.accounts.set_owner(1);self.s=self.b.billing
    def finish(self,key):
        return self.b.archiver.finish(2,b'DOCX','test.docx',{'request_key':key,'answers':{}},'Test','1')
    def test_five_free_then_paid_and_redownload(self):
        for i in range(5):self.finish(str(i))
        self.assertEqual(self.s.summary(2)['free_left'],0)
        with self.assertRaises(InsufficientFunds):self.finish('six')
        self.assertEqual(len(self.b.documents),5)
        self.s.credit(1,2,1000,'payment','one');r=self.finish('six')
        self.assertEqual(self.s.summary(2)['balance'],0)
        self.b.archiver.deliver(r);self.finish('six')
        self.assertEqual(len(self.s.ledger(2)),7)
    def test_failed_delivery_releases_without_charge_then_retry_once(self):
        original=self.b.send_document
        self.b.send_document=lambda *a,**kw:(_ for _ in ()).throw(TimeoutError())
        r=self.finish('failed');self.assertEqual(self.s.summary(2)['free_left'],5)
        self.assertEqual(self.s.reservation(2,'failed')['state'],'released')
        self.b.send_document=original;self.b.archiver.deliver(r);self.b.archiver.deliver(r)
        self.assertEqual(self.s.summary(2)['free_left'],4)
        self.assertEqual(len(self.s.ledger(2)),1)
    def test_holds_prevent_overspending_and_restart_releases(self):
        for i in range(5):self.s.reserve(2,str(i))
        with self.assertRaises(InsufficientFunds):self.s.reserve(2,'extra')
        self.assertEqual(self.s.summary(2)['free_left'],5)
        self.s.credit(1,2,1000,'payment','one');self.s.reserve(2,'paid')
        with self.assertRaises(InsufficientFunds):self.s.reserve(2,'paid2')
        self.assertEqual(self.s.summary(2)['balance'],1000)
        self.s.recover_pending();self.assertEqual(self.s.summary(2)['available'],1000)
        self.assertEqual(self.s.summary(2)['held_free'],0)
    def test_roles_and_idempotent_credit(self):
        self.b.accounts.add_admin(1,3)
        with self.assertRaises(PermissionError):self.s.credit(3,2,1000,'payment','one')
        self.s.grant(1,3,True);self.s.credit(3,2,1000,'payment','one')
        self.assertFalse(self.s.credit(3,2,1000,'payment','one'))
        self.assertEqual(self.s.summary(2)['balance'],1000)
        with self.assertRaises(ValueError):self.s.credit(3,2,2000,'payment','one')
        self.b.accounts.remove_admin(1,3);self.b.accounts.add_admin(1,3)
        self.assertFalse(self.s.is_operator(3))
        with self.assertRaises(PermissionError):self.s.grant(3,3,True)
    def test_document_owner_must_match(self):
        self.s.reserve(2,'one')
        r=self.b.archive_store.create(3,'one','Test','1','test.docx',b'DOCX',{},{} )
        with self.assertRaises(ValueError):self.s.settle(2,'one',r['seq'])
        self.assertEqual(self.s.summary(2)['free_left'],5)
    def test_credit_requires_confirmation_and_current_permission(self):
        self.b.message('/start',chat=2);self.b.accounts.add_admin(1,3);self.s.grant(1,3,True)
        self.b.callback('wallet:credit',chat=3)
        for value in ['2','1000','receipt']:self.b.message(value,chat=3)
        session=self.b.wallet.sessions[3];confirm=self.b.wallet.action(session,'confirm')
        self.assertEqual(self.s.summary(2)['balance'],0)
        self.s.grant(1,3,False);self.b.callback(confirm,chat=3)
        self.assertEqual(self.s.summary(2)['balance'],0)
        self.s.grant(1,3,True);self.b.callback(confirm,chat=3);self.b.callback(confirm,chat=3)
        self.assertEqual(self.s.summary(2)['balance'],1000)
    def test_legacy_download_remains_free(self):
        r=self.b.archive_store.create(2,'legacy','Test','1','test.docx',b'DOCX',{},{} )
        self.b.archiver.deliver(r)
        self.assertEqual(self.s.summary(2)['free_left'],5)
        self.assertEqual(self.s.ledger(2),[])

if __name__=='__main__':unittest.main()
