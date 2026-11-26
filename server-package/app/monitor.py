"""Separate local watchdog: hourly backups, health checks, opt-in channel alerts."""
import json,os,sys,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from operations import atomic_json,make_backup,report_error,utc

def read_json(path,default=None):
    try:return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):return default or {}

def health_issues(runtime,now=None,fetch=None):
    now=time.time() if now is None else now
    issues={}
    status=read_json(runtime/'runtime.json')
    try:age=now-datetime.fromisoformat(status['last_poll_at']).timestamp()
    except (KeyError,ValueError):age=999999
    if status.get('state')!='polling' or age>90:issues['bot']='Bot Telegram xabarlarini qabul qilmayapti.'
    if fetch is None:
        def fetch(url):
            with urllib.request.urlopen(url,timeout=8) as response:return json.load(response).get('ok') is True
    try:
        if not fetch('http://127.0.0.1:8765/health'):raise ValueError()
    except Exception:issues['miniapp']='Mini App mahalliy serveri javob bermayapti.'
    # Server: PUBLIC_URL is the fixed address; empty means bot-only, no public check.
    public=os.environ.get('PUBLIC_URL')
    if public is not None:url=public.strip().rstrip('/')
    else:url=read_json(runtime/'tunnel-runtime.json').get('url','')
    if public is not None and not url:pass
    elif not url.startswith('https://') or (public is None and not url.endswith('.trycloudflare.com')):issues['tunnel']='HTTPS tunnel manzili sozlanmagan.'
    else:
        try:
            if not fetch(url+'/health'):raise ValueError()
        except Exception:issues['tunnel']='Mini App tashqi HTTPS manzilidan ochilmayapti.'
    return issues

class Monitor:
    def __init__(self,runtime,code,notify=None):
        self.runtime,self.code=Path(runtime),Path(code)
        self.notify=notify or self.send
        self.previous=read_json(self.runtime/'monitor-status.json')
        self.failures={};self.active=dict(self.previous.get('incidents',{}));self.event_seen=None;self.event_sent={}
        self.started=time.time()

    def send(self,text):
        config=read_json(self.runtime/'operations-config.json')
        channel=config.get('alert_channel')
        if not config.get('alerts_enabled') or not isinstance(channel,int) or channel>=0:return False
        token=os.environ.get('TELEGRAM_BOT_TOKEN','')
        if not token:return False
        payload=json.dumps({'chat_id':channel,'text':'iHujjat · Tizim nazorati\n\n'+text}).encode()
        request=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',data=payload,headers={'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(request,timeout=15) as response:return json.load(response).get('ok') is True
        except Exception as error:
            # Alert delivery is not itself turned into another alert.
            atomic_json(self.runtime/'alert-delivery.json',{'at':utc(),'state':'failed','error_type':type(error).__name__})
            return False

    def reconcile(self,issues):
        for key in set(self.active)|set(issues):
            if key in issues:
                self.failures[key]=self.failures.get(key,0)+1
                if self.failures[key]>=3 and key not in self.active:
                    if self.notify('⚠️ '+issues[key]):self.active[key]=issues[key]
            else:
                self.failures.pop(key,None)
                if key in self.active and self.notify('✅ Xizmat tiklandi: '+key):self.active.pop(key,None)

    def tick(self):
        backup=read_json(self.runtime/'backup-status.json')
        try:age=time.time()-datetime.fromisoformat(backup['created_at']).timestamp()
        except (KeyError,ValueError):age=999999
        backup_error=None
        if age>=3600:
            try:make_backup(self.runtime,self.code)
            except Exception as error:
                backup_error='Avtomatik zaxira nusxasini olish bajarilmadi.'
                report_error(self.runtime,'backup',error)
        issues=health_issues(self.runtime)
        if backup_error or age>7200 and read_json(self.runtime/'backup-status.json').get('state')!='ok':issues['backup']=backup_error or 'Zaxira nusxasi eskirgan.'
        self.reconcile(issues)
        events=self.runtime/'events.jsonl'
        if events.exists():
            try:
                lines=events.read_text(encoding='utf8').splitlines()
                event=json.loads(lines[-1]) if lines else {}
                marker=event.get('at')
                key=event.get('source','unknown')+':'+event.get('error_type','Error')
                if marker and marker!=self.event_seen and time.time()-self.event_sent.get(key,0)>900:
                    if self.notify('⚠️ Ichki xato: '+key+'. Tafsilotlar mahalliy jurnalda.'):self.event_sent[key]=time.time();self.event_seen=marker
            except (OSError,ValueError):pass
        atomic_json(self.runtime/'monitor-status.json',{'pid':os.getpid(),'state':'monitoring','checked_at':utc(),'incidents':self.active,'health_issues':issues,'backup':read_json(self.runtime/'backup-status.json')})

def main():
    runtime=Path(os.environ['BOT_RUNTIME_DIR']).resolve()
    lock=open(runtime/'monitor.lock','a+b');lock.seek(0)
    if not lock.read(1):lock.write(b'0');lock.flush()
    lock.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:return 0
    monitor=Monitor(runtime,Path(__file__).parent)
    try:
        while True:
            try:monitor.tick()
            except Exception as error:
                report_error(runtime,'monitor',error)
                atomic_json(runtime/'monitor-status.json',{'pid':os.getpid(),'state':'error','checked_at':utc(),'error_type':type(error).__name__})
            time.sleep(30)
    finally:lock.close()

if __name__=='__main__':sys.exit(main())
