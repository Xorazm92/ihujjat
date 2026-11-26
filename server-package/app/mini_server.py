"""Loopback-only Mini App server. No token or database file is served."""
import json
import os
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from bot import Bot
from miniapp import telegram_user,FIELDS,OPTIONAL,NUMERIC,TITLE

ASSETS=Path(__file__).parent/'miniweb'

def main(bot=None,token=None,port=8765):
    token=token or os.environ['TELEGRAM_BOT_TOKEN'];bot=bot or Bot(token)
    class Handler(BaseHTTPRequestHandler):
        def setup(self):super().setup();self.connection.settimeout(10)
        def log_message(self,*args):pass
        def respond(self,status,data,kind='application/json; charset=utf-8'):
            raw=json.dumps(data,ensure_ascii=False).encode() if isinstance(data,dict) else data
            self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','public, max-age=86400' if kind=='image/png' else 'no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' https://telegram.org; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'");self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            path=self.path.split('?')[0]
            if path in {'/privacy','/terms'}:
                from html import escape
                body=bot.privacy.document('terms' if path=='/terms' else 'privacy')
                html='<!doctype html><html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>iHujjat — huquqiy ma’lumot</title><link rel="stylesheet" href="/app.css"><main><article class="card">'+''.join('<p>'+escape(part).replace('\n','<br>')+'</p>' for part in body.split('\n\n'))+'</article></main></html>'
                self.respond(200,html.encode('utf8'),'text/html; charset=utf-8');return
            if path=='/health':self.respond(200,{'ok':True});return
            if path=='/preview-schema':
                self.respond(200,{'title':TITLE,'fields':[dict(id=f['id'],label=f['prompt'],optional=f['id'] in OPTIONAL,digits=NUMERIC.get(f['id'])) for f in FIELDS],'companies':[],'roles':[]});return
            assets={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/app.css':('app.css','text/css; charset=utf-8'),'/logo.png':('logo.png','image/png')}
            if path not in assets:self.respond(404,{'error':'Topilmadi'});return
            name,kind=assets[path];self.respond(200,(ASSETS/name).read_bytes(),kind)
        def do_POST(self):
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=64000:self.respond(413,{'error':'So‘rov hajmi noto‘g‘ri.'});return
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):raise ValueError('So‘rov noto‘g‘ri.')
                owner=telegram_user(data.get('init_data',''),token)
                bot.privacy.require(owner)
                if not bot.billing.has_wallet(owner):raise PermissionError('Avval botda /start bosing.')
                if self.path=='/api/open':result=bot.mini.bootstrap(owner,data.get('template_id','2703'))
                elif self.path=='/api/extract-requisites':result=bot.mini.extract(owner,data.get('request_id',''),data.get('text',''))
                elif self.path=='/api/autofill':
                    spec=bot.mini.context(owner,data.get('request_id',''));result={'answers':bot.mini.fill(owner,data.get('company_id',''),data.get('role',''),spec.id)[0]}
                elif self.path=='/api/validate':
                    answers,errors=bot.mini.normalized(owner,data);spec=bot.mini.context(owner,data.get('request_id',''));result={'answers':answers,'errors':errors,'wallet':dict(bot.billing.summary(owner),special_free=bool(getattr(spec,'special',False)))}
                elif self.path=='/api/submit':result=bot.mini.submit(owner,data)
                elif self.path=='/api/status':
                    state,payload,result,expires=bot.mini.row(owner,data.get('request_id',''));result={'state':state,'result':result}
                else:self.respond(404,{'error':'Topilmadi'});return
                self.respond(200,result)
            except PermissionError as error:self.respond(403,{'error':str(error)})
            except (ValueError,TypeError,KeyError):self.respond(400,{'error':'Ma’lumot noto‘g‘ri yoki sessiya tugagan. Botdan qayta oching.'})
            except Exception as error:
                from operations import report_error
                report_error(Path(os.environ.get('BOT_RUNTIME_DIR',Path(__file__).parent/'runtime')),'miniapp',error)
                self.respond(503,{'error':'Vaqtincha xato. Birozdan so‘ng qayta urinib ko‘ring.'})
    server=HTTPServer(('127.0.0.1',port),Handler);server.timeout=10
    print('Mini App: http://127.0.0.1:'+str(port),flush=True);server.serve_forever()

if __name__=='__main__':main()
