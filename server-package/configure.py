"""Runtime yo'llarini shu serverga moslaydi va Mini App manzilini yozadi."""
import json,sqlite3,sys
from contextlib import closing
from pathlib import Path

def configure(runtime,url=None):
    runtime=Path(runtime).resolve()
    (runtime/'special-config.json').write_text(json.dumps({'engine_root':str(runtime/'special-engine'),'db_path':str(runtime/'special-numbering.sqlite3')},indent=2),encoding='utf8')
    with closing(sqlite3.connect(runtime/'special-numbering.sqlite3',timeout=30)) as db:
        for ident,path in db.execute('SELECT id,path FROM contracts').fetchall():
            if path:db.execute('UPDATE contracts SET path=? WHERE id=?',(str(runtime/'special-generated'/Path(path.replace('\\','/')).name),ident))
        db.commit();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
    with closing(sqlite3.connect(runtime/'companies.sqlite3',timeout=30)) as db:
        if url is not None:
            if url:db.execute("INSERT OR REPLACE INTO access_settings(key,value) VALUES('miniapp_url',?)",(url,))
            else:db.execute("DELETE FROM access_settings WHERE key='miniapp_url'")
        db.commit();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'

if __name__=='__main__':
    configure(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None);print('Sozlandi.')
