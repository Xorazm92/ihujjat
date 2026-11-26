import io
import sqlite3
import unittest
import urllib.error
from archive import ArchiveStore
from test_bot import FakeBot

class ArchiveTests(unittest.TestCase):
    def create(self,b,owner=1,key='one'):
        return b.archive_store.create(owner,key,'Test document','2703','test.docx',b'DOCX_BYTES',{'name':'snapshot'},{'name':'TEST MCHJ'})
    def test_ids_request_idempotence_snapshot_and_reload(self):
        b=FakeBot();r=self.create(b);same=self.create(b,key='one');other=self.create(b,key='two')
        self.assertRegex(r['document_id'],r'^HJ-\d{4}-\d{6}$');self.assertEqual(r['seq'],same['seq']);self.assertNotEqual(r['document_id'],other['document_id'])
        self.assertEqual(r['docx'],b'DOCX_BYTES');self.assertEqual(ArchiveStore(b.companies.db).row(r['seq'],1)['answers'],r['answers'])
        self.assertIsNone(b.archive_store.row(r['seq'],2));self.assertTrue(r['filename'].startswith(r['document_id']))
    def test_channel_receipt_and_private_copy_download(self):
        b=FakeBot();b.accounts.set_owner(1);b.archive_store.bind_channel(1,b.accounts,-1001,'Archive');r=self.create(b)
        archived=b.archiver.archive_one(r);self.assertEqual(archived['archive_state'],'archived');self.assertEqual(archived['channel_id'],-1001)
        self.assertEqual(len(b.documents),1);b.archiver.archive_one(archived);self.assertEqual(len(b.documents),1)
        self.assertTrue(b.archiver.deliver(archived));self.assertEqual(b.calls[-1][0],'copyMessage');self.assertEqual(b.calls[-1][1]['chat_id'],1)
        self.assertEqual(b.calls[-1][1]['message_id'],archived['message_id'])
        b.archive_store.bind_channel(1,b.accounts,-1002,'New archive')
        b.archiver.deliver(b.archive_store.row(r['seq']));self.assertEqual(b.calls[-1][1]['from_chat_id'],-1001)
    def test_missing_channel_and_delivery_failure_leave_document_saved(self):
        b=FakeBot();session={'request_key':'flow','answers':{'name':'Old name'}}
        b.send_document=lambda *args,**kwargs:(_ for _ in ()).throw(TimeoutError())
        r=b.archiver.finish(1,b'DOCX','doc.docx',session,'Doc','1')
        self.assertEqual(r['delivery_state'],'unknown');self.assertEqual(r['archive_state'],'unconfigured');self.assertEqual(r['docx'],b'DOCX')
        self.assertEqual(len(b.archive_store.owned(1)),1)
        same=b.archiver.finish(1,b'CHANGED','doc.docx',session,'Changed','1')
        self.assertEqual(same['seq'],r['seq']);self.assertEqual(same['docx'],b'DOCX')
    def test_unknown_archive_upload_requires_explicit_retry(self):
        b=FakeBot();b.accounts.set_owner(1);b.archive_store.bind_channel(1,b.accounts,-1001,'Archive');r=self.create(b)
        calls=[]
        def timeout(*args,**kwargs):calls.append(args);raise TimeoutError()
        b.send_document=timeout;r=b.archiver.archive_one(r);self.assertEqual(r['archive_state'],'unknown')
        b.archiver.archive_one(r);self.assertEqual(len(calls),1)
        b.archiver.archive_one(r,force=True);self.assertEqual(len(calls),2)
    def test_channel_deleted_falls_back_to_file_id_and_local(self):
        b=FakeBot();b.accounts.set_owner(1);b.archive_store.bind_channel(1,b.accounts,-1001,'Archive');r=b.archiver.archive_one(self.create(b))
        methods=[]
        def api(method,**payload):
            methods.append(method)
            if method=='copyMessage':raise urllib.error.HTTPError('hidden',400,'not found',{},None)
            return {'message_id':2}
        b.api=api;self.assertTrue(b.archiver.deliver(r));self.assertEqual(methods,['copyMessage','sendDocument'])
        def fail_api(method,**payload):raise urllib.error.HTTPError('hidden',400,'not found',{},None)
        b.api=fail_api;self.assertTrue(b.archiver.deliver(r));self.assertEqual(len(b.documents),2)
    def test_history_ownership_stale_buttons_and_group_access(self):
        b=FakeBot();r=self.create(b);b.callback('history');s=b.archive.sessions[1];old=b.archive.action(s,'open',str(r['seq']))
        b.callback(old);s=b.archive.sessions[1];download=b.archive.action(s,'download',str(r['seq']))
        b.callback('history',chat=2);other=b.archive.sessions[2];before=len(b.documents)
        b.callback(b.archive.action(other,'download',str(r['seq'])),chat=2);self.assertEqual(len(b.documents),before)
        b.callback(download);self.assertEqual(len(b.documents),before+1)
        b.callback(old);self.assertIn('eskirgan',b.calls[-1][1]['text'])
        b.callback('history',chat=3,kind='group');self.assertNotIn(3,b.archive.sessions)
    def test_owner_channel_binding_confirmation_permissions_and_forward(self):
        b=FakeBot();b.accounts.set_owner(1);base=b.api
        def api(method,**payload):
            if method=='getChat':return {'id':-1001,'type':'channel','title':'Archive'}
            if method=='getMe':return {'id':999}
            if method=='getChatMember':return {'status':'administrator','can_post_messages':True}
            return base(method,**payload)
        b.api=api;b.callback('archive:bind',chat=2);self.assertNotIn(2,b.archive.sessions)
        b.callback('archive:bind');b.message('-1001');s=b.archive.sessions[1];self.assertIsNone(b.archive_store.channel())
        b.callback(b.archive.action(s,'bindconfirm'));self.assertEqual(b.archive_store.channel()['id'],-1001)
        b.callback('archive:bind');b.handle({'message':{'from':{'id':1},'chat':{'id':1,'type':'private'},'forward_origin':{'type':'channel','chat':{'id':-1001}}}})
        self.assertEqual(b.archive.sessions[1]['mode'],'review')
        b.accounts.set_owner(4);b.callback(b.archive.action(b.archive.sessions[1],'bindconfirm'));self.assertEqual(b.archive_store.channel()['id'],-1001)
    def test_queue_retry_and_owner_only_receipts(self):
        b=FakeBot();b.accounts.set_owner(1);b.archive_store.bind_channel(1,b.accounts,-1001,'Archive');r=self.create(b)
        b.callback('archive:queue',chat=2);self.assertNotIn(2,b.archive.sessions)
        b.callback('archive:queue');s=b.archive.sessions[1];b.callback(b.archive.action(s,'retrycheck',str(r['seq'])));self.assertFalse(b.documents)
        confirm=b.archive.action(s,'retryconfirm');b.callback(confirm);self.assertEqual(len(b.documents),1)
        b.callback(confirm);self.assertEqual(len(b.documents),1)
    def test_known_upload_failure_and_unknown_private_copy(self):
        b=FakeBot();b.accounts.set_owner(1);b.archive_store.bind_channel(1,b.accounts,-1001,'Archive');r=self.create(b)
        normal=b.send_document
        b.send_document=lambda *a,**kw:(_ for _ in ()).throw(urllib.error.HTTPError('hidden',403,'forbidden',{},None))
        r=b.archiver.archive_one(r);self.assertEqual(r['archive_state'],'failed')
        b.send_document=normal;r=b.archiver.archive_one(r);self.assertEqual(r['archive_state'],'archived')
        b.api=lambda *a,**kw:(_ for _ in ()).throw(TimeoutError())
        before=len(b.documents);self.assertFalse(b.archiver.deliver(r));self.assertEqual(len(b.documents),before)

if __name__=='__main__':unittest.main()
