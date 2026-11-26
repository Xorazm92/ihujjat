"""Local polling runner with a process lock and secret-free health status."""
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from bot import Bot
from operations import report_error

def main():
    folder = Path(os.environ.get('BOT_RUNTIME_DIR', Path(__file__).parent/'runtime')).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    lock = open(folder/'process.lock', 'a+b')
    lock.seek(0)
    if not lock.read(1):lock.write(b'0');lock.flush()
    lock.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:
        print('Botning mahalliy nusxasi allaqachon ishlayapti.', flush=True)
        return 1
    token=os.environ.get('TELEGRAM_BOT_TOKEN','').strip()
    if not token:
        print('Token sozlanmagan.',flush=True);return 1
    status={'pid':os.getpid(),'username':os.environ.get('BOT_USERNAME',''),
            'started_at':datetime.now(timezone.utc).isoformat(),'state':'starting'}
    def save():
        temp=folder/'runtime.tmp'
        temp.write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf8')
        temp.replace(folder/'runtime.json')
    save()
    class LocalBot(Bot):
        def privacy_maintenance(self):
            if time.time()-getattr(self,'last_privacy_maintenance',0)<3600:return
            from retention import maintain
            try:
                result=maintain(self)
                from operations import atomic_json
                atomic_json(folder/'retention-status.json',dict(result,checked_at=datetime.now(timezone.utc).isoformat()))
                self.last_privacy_maintenance=time.time()
            except Exception as error:
                self.report_error('retention',error)
                self.last_privacy_maintenance=time.time()-3300
        def report_error(self,source,error):
            report_error(folder,source,error)
        def api(self,method,**payload):
            result=super().api(method,**payload)
            if method=='getUpdates':
                status.update(state='polling',last_poll_at=datetime.now(timezone.utc).isoformat())
                save()
            return result
    try:
        bot=LocalBot(token)
        bot.billing.recover_pending()
        bot.broadcast.recover()
        bot.mini.recover()
        bot.privacy_maintenance()
        identity=bot.api('getMe');status['username']=identity['username'];status['bot_id']=identity['id'];save()
        bot.run()
    except KeyboardInterrupt:
        status.update(state='stopped');save()
    except BaseException as error:
        report_error(folder,'bot-stopped',error)
        # Never print exception text: HTTP exceptions can include the token URL.
        status.update(state='failed',error_type=type(error).__name__);save()
        print('Bot to‘xtadi. Xato turi: '+type(error).__name__,flush=True)
        return 1
    finally:
        lock.close()
    return 0

if __name__=='__main__':sys.exit(main())
