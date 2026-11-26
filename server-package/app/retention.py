"""Erase expired content while keeping billing totals and manual channel references."""
import json,sqlite3,time
from pathlib import Path
from datetime import datetime,timezone,timedelta
from contextlib import closing

def maintain(bot,dry_run=False,current=None):
    privacy=bot.privacy
    if not privacy.enabled():return {'expired':0,'drafts':0,'finished':0}
    current=current or datetime.now(timezone.utc);cutoff=(current-timedelta(days=privacy.config['retention_days'])).isoformat()
    rows=bot.companies.db.execute('SELECT seq,request_key FROM generated_documents WHERE erased_at IS NULL AND julianday(created_at)<julianday(?)',(cutoff,)).fetchall()
    db=bot.companies.db
    if dry_run:return {'expired':len(rows)}
    runtime=Path(__import__('os').environ.get('BOT_RUNTIME_DIR',Path(__file__).parent/'runtime')).resolve()
    configpath=runtime/'special-config.json'
    # Only current bot's exact legacy IDs and files inside its own output folder.
    for seq,key in rows:
        if key.startswith('special:') and configpath.exists():
            config=json.loads(configpath.read_text(encoding='utf8'));ident='unified_'+key.replace(':','_')
            with closing(sqlite3.connect(config['db_path'])) as legacy:
                row=legacy.execute('SELECT path FROM contracts WHERE id=?',(ident,)).fetchone()
                if row and row[0]:
                    file=Path(row[0]).resolve();allowed=(runtime/'special-generated').resolve()
                    if file.parent!=allowed:raise ValueError('Special file path outside this runtime')
                    if file.exists():file.unlink()
                    legacy.execute('PRAGMA secure_delete=ON')
                    legacy.execute("UPDATE contracts SET data='{}',path='' WHERE id=?",(ident,))
                    legacy.commit()
    db.execute('PRAGMA secure_delete=ON')
    with db:
        for seq,key in rows:
            db.execute("UPDATE generated_documents SET docx=?,answers='{}',firm='{}',file_id=NULL,erased_at=? WHERE seq=?",(b'',current.isoformat(),seq))
        drafts=db.execute("DELETE FROM mini_requests WHERE state='draft' AND expires<?",(current.timestamp(),)).rowcount
        finished=0
        for ident,payload in db.execute("SELECT id,payload FROM mini_requests WHERE state NOT IN ('draft','queued','processing')").fetchall():
            value=json.loads(payload or '{}')
            if set(value)-{'template_id'}:
                db.execute('UPDATE mini_requests SET payload=? WHERE id=?',(json.dumps({'template_id':value.get('template_id','2703')}),ident));finished+=1
    return {'expired':len(rows),'drafts':drafts,'finished':finished}
