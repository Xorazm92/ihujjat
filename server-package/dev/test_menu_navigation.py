import unittest
from test_bot import FakeBot

class MenuNavigationTests(unittest.TestCase):
    def test_nested_navigation_reuses_clicked_message(self):
        bot=FakeBot()
        for data in ['documents','section:contracts','section:contracts.0','profile','companies','wallet','history','sp:home','home']:
            bot.calls.clear()
            bot.handle({'callback_query':{'id':'test','from':{'id':1},'message':{'message_id':42,'chat':{'id':1,'type':'private'},'text':'Old menu'},'data':data}})
            menus=[(method,payload) for method,payload in bot.calls if payload.get('reply_markup',{}).get('inline_keyboard')]
            self.assertTrue(menus,data)
            for method,payload in menus:
                self.assertEqual(method,'editMessageText',data)
                self.assertEqual(payload['message_id'],42)
            self.assertNotIn('api',bot.__dict__)

    def test_command_sends_new_bot_message(self):
        bot=FakeBot()
        bot.handle({'message':{'message_id':42,'chat':{'id':1,'type':'private'},'from':{'id':1},'text':'/documents'}})
        self.assertTrue(any(method=='sendMessage' for method,_ in bot.calls))
        self.assertFalse(any(method=='editMessageText' for method,_ in bot.calls))
