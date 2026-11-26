import unittest
from test_bot import FakeBot

class SpecialTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.accounts.set_owner(1);self.b.accounts.add_admin(1,3)
    def test_request_and_owner_approval(self):
        self.b.callback('sp:home',chat=2);self.assertFalse(self.b.special.allowed(2))
        self.b.callback('sp:request',chat=2)
        self.assertEqual(self.b.companies.db.execute('SELECT state FROM special_access WHERE user_id=2').fetchone()[0],'pending')
        self.b.callback('sp:access');s=self.b.special.sessions[1]
        self.b.callback('sp:'+s['nonce']+':access:2');s=self.b.special.sessions[1]
        self.assertFalse(self.b.special.allowed(2))
        self.b.callback('sp:'+s['nonce']+':confirm');self.assertTrue(self.b.special.allowed(2))
    def test_delegated_operator_revocation_and_admin_removal(self):
        with self.assertRaises(PermissionError):self.b.special.decide(3,2,'approved')
        with self.assertRaises(PermissionError):self.b.special.grant_operator(3,3,True)
        self.b.special.grant_operator(1,3,True);self.b.special.decide(3,2,'approved')
        self.assertTrue(self.b.special.allowed(2))
        self.b.accounts.remove_admin(1,3);self.b.accounts.add_admin(1,3)
        self.assertFalse(self.b.special.operator(3))
        with self.assertRaises(PermissionError):self.b.special.decide(3,2,'revoked')
    def test_special_free_even_with_no_free_limit_or_balance(self):
        self.b.billing.ensure(2)
        with self.b.companies.db:self.b.companies.db.execute('UPDATE wallets SET free_used=5 WHERE user_id=2')
        with self.assertRaises(PermissionError):self.b.billing.reserve(2,'special:one')
        self.b.special.decide(1,2,'approved')
        row=self.b.archiver.finish(2,b'DOCX','test.docx',{'request_key':'special:one','answers':{}},'Doimiy xizmat shartnomasi','sp_r_1')
        self.assertEqual(row['delivery_state'],'delivered');self.assertEqual(self.b.billing.summary(2)['balance'],0)
        self.assertEqual(self.b.billing.summary(2)['free_left'],0)
        self.b.archiver.deliver(row);self.assertEqual(len(self.b.billing.ledger(2)),1)
        self.assertEqual(self.b.billing.reservation(2,'special:one')['kind'],'special')
    def test_forged_callbacks_and_mini_routes_denied(self):
        self.b.callback('sp:request',chat=2,kind='group')
        self.assertIsNone(self.b.companies.db.execute('SELECT 1 FROM special_access WHERE user_id=2').fetchone())
        with self.assertRaises(PermissionError):self.b.mini.bootstrap(2,'sp_r_1')
        self.b.callback('doc:start:sp_r_1',chat=2);self.assertFalse(self.b.legal.active)

if __name__=='__main__':unittest.main()
