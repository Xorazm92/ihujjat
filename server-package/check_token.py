"""Token shu botnikimi va boshqa joyda ishlamayaptimi, tekshiradi. Tokenni chiqarmaydi."""
import json,os,sys,time,urllib.error,urllib.request
BOT_ID=8742836086
base='https://api.telegram.org/bot'+os.environ['TELEGRAM_BOT_TOKEN']+'/'
def call(method):
    with urllib.request.urlopen(base+method,timeout=25) as response:return json.load(response)
try:
    me=call('getMe')['result']
except Exception as error:
    print('Token tekshiruvdan o‘tmadi: '+type(error).__name__);sys.exit(1)
if me['id']!=BOT_ID:print('Bu token boshqa botniki: @'+me['username']);sys.exit(1)
print('Bot tasdiqlandi: @'+me['username'])
for attempt in range(4):
    try:call('getUpdates?limit=1&timeout=0')
    except urllib.error.HTTPError as error:
        if error.code==409:print('Bot hali boshqa joyda ishlayapti (409). Avval eski nusxani to‘xtating.');sys.exit(2)
    time.sleep(2)
