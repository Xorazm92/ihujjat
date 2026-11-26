import json
import unittest
from types import SimpleNamespace
from test_bot import FakeBot

class SpecialOrderTests(unittest.TestCase):
    def setUp(self):
        self.b=FakeBot();self.b.accounts.set_owner(1);self.b.billing.ensure(1)
        companies=[SimpleNamespace(id=str(i),full_name='FIRMA '+str(i),inn='123456789',address='Address',bank='Bank',account='00208000123456789012',mfo='00123',director='Director',phone='') for i in range(1,11)]
        fields=SimpleNamespace(OPTIONAL={'account','mfo','bank','director','phone'},field_order=lambda kind:['name','inn','address','account','bank','mfo','director','phone','contract_date'],label=lambda key,kind:key,validate=lambda key,value:value,validate_complete=lambda kind,answers:None)
        self.b.special._engine={'companies':SimpleNamespace(COMPANIES=companies,BY_ID={c.id:c for c in companies}),'fields':fields}
        with self.b.companies.db:self.b.companies.db.execute("INSERT INTO access_settings VALUES ('miniapp_url','https://mini.example.test')")
    def test_templates_before_issuer_and_method_before_bot_issuer(self):
        self.b.callback('sp:kind:r');self.assertNotIn('FIRMA',str(next(payload for method,payload in reversed(self.b.calls) if method=='editMessageText')))
        self.assertIn('sp:template:r',str(next(payload for method,payload in reversed(self.b.calls) if method=='editMessageText')))
        self.b.callback('sp:template:r');self.assertIn('doc:start:sp_r',str(next(payload for method,payload in reversed(self.b.calls) if method=='editMessageText')));self.assertNotIn('FIRMA',str(next(payload for method,payload in reversed(self.b.calls) if method=='editMessageText')))
        self.b.callback('doc:start:sp_r');self.assertIn('Mini App orqali',str(next(payload for method,payload in reversed(self.b.calls) if method=='sendMessage')));self.assertNotIn('FIRMA',str(next(payload for method,payload in reversed(self.b.calls) if method=='sendMessage')))
        self.b.callback('fill:bot:sp_r');flow=self.b.legal.active[1];s=flow.sessions[1]
        self.assertEqual(s['mode'],'issuer');self.assertIn('FIRMA 10',str(next(payload for method,payload in reversed(self.b.calls) if method=='sendMessage')))
        self.b.callback(flow.action(s,'issuer3'))
        self.assertEqual(flow.spec.issuer,'3');self.assertEqual(s['mode'],'question');self.assertEqual(s['answers'],{})
    def test_mini_requires_issuer_then_binds_selection_to_job(self):
        opened=self.b.mini.bootstrap(1,'sp_r')
        self.assertEqual(opened['issuer_id'],'');self.assertEqual(len(opened['issuers']),10)
        p={'request_id':opened['request_id'],'answers':{f['id']:'TEST' for f in opened['fields']}}
        self.assertIn('issuer_id',self.b.mini.normalized(1,p)[1]);self.assertFalse(self.b.mini.pending())
        p['issuer_id']='999';self.assertEqual(self.b.mini.submit(1,p)['state'],'invalid')
        p['issuer_id']='3';self.assertEqual(self.b.mini.submit(1,p)['state'],'queued')
        self.assertEqual(json.loads(self.b.mini.row(1,p['request_id'])[1])['template_id'],'sp_r_3')
        self.assertEqual(self.b.billing.summary(1)['free_left'],5)
        from unittest.mock import patch
        from special import SpecialSpec
        seen=[]
        def generated(spec,owner,key,answers):seen.append(spec.issuer);return b'DOCX'
        with patch.object(SpecialSpec,'make_for',generated):self.b.mini.process()
        self.assertEqual(seen,['3']);self.assertEqual(len(self.b.archive_store.owned(1)),1)
        self.assertEqual(self.b.billing.summary(1)['free_left'],5)
    def test_once_issuer_restrictions_retained(self):
        opened=self.b.mini.bootstrap(1,'sp_o')
        self.assertEqual([c['id'] for c in opened['issuers']],['2'])
        with self.assertRaises(ValueError):self.b.mini.spec('sp_o',1).for_issuer('1')
    def test_permission_enforced_before_schema_or_issuer(self):
        with self.assertRaises(PermissionError):self.b.mini.bootstrap(2,'sp_r')
        spec=self.b.mini.spec('sp_r',1)
        with self.assertRaises(ValueError):spec.make_for(1,'special:test',{})

if __name__=='__main__':unittest.main()
