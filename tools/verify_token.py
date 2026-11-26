import os,json,sys,urllib.request
try:
    token=os.environ['TELEGRAM_BOT_TOKEN']
    request=urllib.request.Request('https://api.telegram.org/bot'+token+'/getMe')
    with urllib.request.urlopen(request,timeout=25) as response:result=json.load(response)
    assert result.get('ok') and result['result']['id']==8742836086
    print('Verified bot: @'+result['result']['username'])
except Exception as error:
    print('Token verification failed: '+type(error).__name__);sys.exit(1)
