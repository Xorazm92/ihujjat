import hashlib,hmac,json,time,unittest
from urllib.parse import urlencode
from miniapp import telegram_user
from test_bot import FakeBot,sample_answers

def signed(user=2,age=0,token='OFFLINE'):
    data={'auth_date':str(int(time.time())-age),'user':json.dumps({'id':user})}
    secret=hmac.new(b'WebAppData',token.encode(),hashlib.sha256).digest()
    data['hash']=hmac.new(secret,'\n'.join(k+'='+data[k] for k in sorted(data)).encode(),hashlib.sha256).hexdigest()
    return urlencode(data)

class MiniTests(unittest.TestCase):
    def setUp(self):self.b=FakeBot();self.b.billing.ensure(2);self.b.accounts.set_owner(1)
    def payload(self):return {'request_id':self.b.mini.create(2),'answers':sample_answers()}
    def test_auth_signature_age_duplicates_and_forgery(self):
        self.assertEqual(telegram_user(signed(),'OFFLINE'),2)
        for raw in [signed(token='WRONG'),signed(age=4000),signed()+'&user=forged']:
            with self.assertRaises((ValueError,PermissionError)):telegram_user(raw,'OFFLINE')
    def test_invalid_fields_and_foreign_session(self):
        p=self.payload();p['answers']['10']='bad'
        self.assertEqual(self.b.mini.submit(2,p)['state'],'invalid')
        with self.assertRaises(PermissionError):self.b.mini.submit(3,p)
        self.assertFalse(self.b.mini.pending());self.assertEqual(self.b.billing.summary(2)['free_left'],5)
    def test_submit_delivery_and_idempotent_retry(self):
        p=self.payload();self.b.mini.submit(2,p);self.b.mini.submit(2,p)
        self.assertEqual(self.b.billing.summary(2)['free_left'],5)
        self.b.mini.process();self.b.mini.submit(2,p);self.b.mini.process()
        self.assertEqual(len(self.b.documents),1);self.assertEqual(self.b.billing.summary(2)['free_left'],4)
        self.assertEqual(self.b.mini.row(2,p['request_id'])[0],'done')
    def test_company_ownership_and_autofill(self):
        ident=self.b.companies.save(2,{'name':'TEST MCHJ','stir':'123456789'})
        result,company=self.b.mini.fill(2,ident,'tenant');self.assertEqual(result['19'],'123456789')
        with self.assertRaises(PermissionError):self.b.mini.fill(3,ident,'tenant')
    def test_balance_blocks_generation(self):
        with self.b.companies.db:self.b.companies.db.execute('UPDATE wallets SET free_used=5 WHERE user_id=2')
        p=self.payload();self.b.mini.submit(2,p);self.b.mini.process()
        self.assertFalse(self.b.documents);self.assertEqual(self.b.mini.row(2,p['request_id'])[0],'failed')
    def test_recovery_and_no_duplicate_active_job(self):
        p=self.payload();other=self.payload();self.b.mini.submit(2,p)
        with self.assertRaises(ValueError):self.b.mini.submit(2,other)
        with self.b.companies.db:self.b.companies.db.execute("UPDATE mini_requests SET state='processing'")
        self.b.mini.recover();self.assertFalse(self.b.mini.pending())
        self.assertFalse(self.b.documents)

if __name__=='__main__':unittest.main()
