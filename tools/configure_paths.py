import json,sys,sqlite3
from pathlib import Path
from contextlib import closing

def configure(root):
    root=Path(root).resolve();runtime=root/'work/ihujjat-runtime'
    config={'engine_root':str(runtime/'special-engine'),'db_path':str(runtime/'special-numbering.sqlite3')}
    (runtime/'special-config.json').write_text(json.dumps(config,indent=2),encoding='utf8')
    with closing(sqlite3.connect(runtime/'companies.sqlite3')) as db:
        db.execute("DELETE FROM access_settings WHERE key='miniapp_url'");db.commit()
        assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
    with closing(sqlite3.connect(runtime/'special-numbering.sqlite3')) as db:
        for ident,path in db.execute('SELECT id,path FROM contracts').fetchall():
            if path:
                file=runtime/'special-generated'/Path(path.replace('\\','/')).name
                if not file.is_file():raise FileNotFoundError('Special document missing')
                db.execute('UPDATE contracts SET path=? WHERE id=?',(str(file.resolve()),ident))
        db.commit();assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
    print('Paths and both databases verified. Existing balances and documents preserved.')

if __name__=='__main__':configure(sys.argv[1])
