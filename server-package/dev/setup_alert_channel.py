"""Run locally with the token in the environment; verify before enabling alerts."""
import json,os,sys
from pathlib import Path
from bot import Bot
from operations import atomic_json

def main():
    folder=Path(os.environ['BOT_RUNTIME_DIR']);bot=Bot(os.environ['TELEGRAM_BOT_TOKEN'])
    target=sys.argv[1];target=int(target) if target.lstrip('-').isdigit() else target
    identity=bot.api('getMe');chat=bot.api('getChat',chat_id=target)
    if chat.get('type')!='channel':raise ValueError('A channel is required')
    member=bot.api('getChatMember',chat_id=chat['id'],user_id=identity['id'])
    if member.get('status') not in {'administrator','creator'} or not member.get('can_post_messages'):raise PermissionError('Bot needs post permission')
    # Validate delivery before committing the configuration.
    bot.api('sendMessage',chat_id=chat['id'],text='✅ iHujjat tizim nazorati ulandi.\n\nBu kanalga bot, Mini App, HTTPS tunnel va zaxiralashdagi xatolar haqida bildirishnomalar yuboriladi. Tokenlar va hujjat matnlari yuborilmaydi.')
    atomic_json(folder/'operations-config.json',{'alerts_enabled':True,'alert_channel':chat['id']})
    print(json.dumps({'alerts_enabled':True,'channel_id':chat['id'],'title':chat['title']},ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print('Channel setup failed:',type(error).__name__);sys.exit(1)
