import unittest
from test_bot import FakeBot

class BroadcastTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.accounts.set_owner(1);self.b.accounts.add_admin(1,3)
        self.b.message('/start',chat=2)
    def draft(self):
        self.b.callback('bc:new',chat=3);self.b.message('Test announcement',chat=3)
        return 'bc:'+self.b.broadcast.sessions[3]['nonce']+':send'
    def test_grant_owner_only_and_revoke_on_admin_removal(self):
        with self.assertRaises(PermissionError):self.b.broadcast.grant(3,3,True)
        self.b.callback('bc:new',chat=3);self.assertNotIn(3,self.b.broadcast.sessions)
        self.b.broadcast.grant(1,3,True);self.assertTrue(self.b.broadcast.allowed(3))
        self.b.accounts.remove_admin(1,3);self.b.accounts.add_admin(1,3)
        self.assertFalse(self.b.broadcast.allowed(3))
    def test_confirmation_dedup_receipts_and_no_automatic_resend(self):
        self.b.broadcast.grant(1,3,True);action=self.draft()
        self.assertFalse(self.b.broadcast.pending())
        self.b.callback(action,chat=3);self.b.callback(action,chat=3)
        self.assertEqual(self.b.companies.db.execute('SELECT COUNT(*) FROM broadcasts').fetchone()[0],1)
        self.b.broadcast.process();self.assertFalse(self.b.broadcast.pending())
        before=len(self.b.calls);self.b.broadcast.process();self.assertEqual(before,len(self.b.calls))
    def test_revocation_before_confirm_and_during_queue(self):
        self.b.broadcast.grant(1,3,True);action=self.draft();self.b.broadcast.grant(1,3,False)
        self.b.callback(action,chat=3);self.assertFalse(self.b.broadcast.pending())
        self.b.broadcast.grant(1,3,True);action=self.draft();self.b.callback(action,chat=3)
        self.b.broadcast.grant(1,3,False);self.b.broadcast.process()
        self.assertFalse(self.b.broadcast.pending())
        self.assertEqual(self.b.companies.db.execute("SELECT COUNT(*) FROM broadcast_recipients WHERE state='sent'").fetchone()[0],0)
    def test_uncertain_delivery_no_duplicate_and_recover(self):
        self.b.broadcast.grant(1,3,True);self.b.callback(self.draft(),chat=3)
        self.b.api=lambda *a,**kw:(_ for _ in ()).throw(TimeoutError())
        self.b.broadcast.process();self.assertFalse(self.b.broadcast.pending())
        self.assertTrue(self.b.companies.db.execute("SELECT 1 FROM broadcast_recipients WHERE state='unknown'").fetchone())
    def test_owner_ui_and_group_denial(self):
        self.b.callback('owner');self.assertIn('bc:permissions',str(self.b.calls[-1]))
        self.b.callback('bc:permissions');s=self.b.broadcast.sessions[1]
        self.b.callback('bc:'+s['nonce']+':select:3');s=self.b.broadcast.sessions[1]
        self.b.callback('bc:'+s['nonce']+':grant');self.assertTrue(self.b.broadcast.allowed(3))
        self.b.callback('bc:new',chat=3,kind='group');self.assertNotIn(3,self.b.broadcast.sessions)

if __name__=='__main__':unittest.main()
