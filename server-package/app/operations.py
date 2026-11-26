"""Local consistent backups and secret-free incident reporting."""
import hashlib,json,os,sqlite3,tempfile,time,zipfile
from datetime import datetime,timezone
from pathlib import Path
from contextlib import closing

def utc():return datetime.now(timezone.utc).isoformat()
def atomic_json(path,value):
    path=Path(path);temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8');os.replace(temp,path)

def report_error(folder,source,error):
    """Never persist exception messages, URLs, document content or tokens."""
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    event={'at':utc(),'source':source,'error_type':type(error).__name__}
    code=getattr(error,'code',None)
    if isinstance(code,int):event['http_status']=code
    path=folder/'events.jsonl'
    if path.exists() and path.stat().st_size>1024*1024:os.replace(path,folder/'events.previous.jsonl')
    with path.open('a',encoding='utf8') as stream:stream.write(json.dumps(event)+'\n')

def snapshot_database(source,target):
    source=Path(source)
    with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True,timeout=10)) as src:
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst,pages=128,sleep=.05)
            if dst.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise RuntimeError('Backup database invalid')

def snapshot_numbering(source,target):
    # The shared legacy database also contains another service's customer data.
    # Back up the number allocator only; this bot's documents are in its own DB.
    with closing(sqlite3.connect(Path(source).resolve().as_uri()+'?mode=ro',uri=True)) as src:
        rows=src.execute('SELECT company,kind,year,last_number FROM counters').fetchall()
    with closing(sqlite3.connect(target)) as dst:
        dst.execute('CREATE TABLE counters(company TEXT,kind TEXT,year INTEGER,last_number INTEGER,PRIMARY KEY(company,kind,year))')
        dst.executemany('INSERT INTO counters VALUES (?,?,?,?)',rows);dst.commit()

def make_backup(runtime,code,now=None):
    runtime,code=Path(runtime).resolve(),Path(code).resolve()
    moment=now or datetime.now(timezone.utc)
    backups=runtime/'backups';backups.mkdir(exist_ok=True)
    name='ihujjat-'+moment.strftime('%Y%m%dT%H%M%S%fZ')+'.zip'
    destination=backups/name
    with tempfile.TemporaryDirectory(prefix='snapshot-',dir=backups) as temporary:
        staging=Path(temporary)
        snapshot_database(runtime/'companies.sqlite3',staging/'companies.sqlite3')
        files={'runtime/companies.sqlite3':staging/'companies.sqlite3'}
        for config_name in ['privacy-config.json','operations-config.json']:
            if (runtime/config_name).exists():files['runtime/'+config_name]=runtime/config_name
        configpath=runtime/'special-config.json'
        if configpath.exists():
            config=json.loads(configpath.read_text(encoding='utf8'))
            snapshot_numbering(config['db_path'],staging/'special-numbering.sqlite3')
            files['runtime/special-numbering.sqlite3']=staging/'special-numbering.sqlite3'
            files['runtime/special-config.json']=configpath
            engine=Path(config['engine_root']).resolve()
            for file in engine.rglob('*'):
                if file.is_file() and '__pycache__' not in file.parts and file.suffix in {'.py','.json','.docx'}:files['runtime/special-engine/'+file.relative_to(engine).as_posix()]=file
        for file in code.rglob('*'):
            relative=file.relative_to(code)
            if file.is_file() and not {'runtime','__pycache__','.git'} & set(relative.parts) and file.suffix in {'.py','.json','.docx','.html','.css','.js','.ps1','.md','.txt','.png'}:
                files['code/'+relative.as_posix()]=file
        manifest={'version':1,'created_at':moment.isoformat(),'main_database':'runtime/companies.sqlite3','files':{}}
        tempzip=backups/(name+'.partial')
        try:
            with zipfile.ZipFile(tempzip,'w',zipfile.ZIP_DEFLATED) as archive:
                for member,file in sorted(files.items()):
                    content=file.read_bytes();manifest['files'][member]=hashlib.sha256(content).hexdigest();archive.writestr(member,content)
                archive.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
            verify_backup(tempzip)
            os.replace(tempzip,destination)
        finally:
            if tempzip.exists():tempzip.unlink()
    prune_backups(backups,moment)
    atomic_json(runtime/'backup-status.json',{'state':'ok','created_at':moment.isoformat(),'file':name,'bytes':destination.stat().st_size})
    return destination

def verify_backup(path):
    with zipfile.ZipFile(path) as archive:
        manifest=json.loads(archive.read('manifest.json'))
        for member,digest in manifest['files'].items():
            if hashlib.sha256(archive.read(member)).hexdigest()!=digest:raise ValueError('Backup checksum mismatch')
        if 'runtime/companies.sqlite3' not in manifest['files']:raise ValueError('Backup database missing')
    return manifest

def prune_backups(folder,current=None):
    folder=Path(folder).resolve()
    files=sorted(folder.glob('ihujjat-*.zip'),reverse=True)
    current=current or datetime.now(timezone.utc)
    cutoff=current.timestamp()-7*86400
    expired=[]
    for file in files:
        try:stamp=datetime.strptime(file.stem[8:],'%Y%m%dT%H%M%S%fZ').replace(tzinfo=timezone.utc).timestamp()
        except ValueError:continue
        if stamp<cutoff:expired.append(file)
    files=[file for file in files if file not in expired]
    # Latest 24 hourly snapshots plus one newest snapshot per day for seven days.
    keep=set(files[:24]);days=set()
    for file in files:
        day=file.name[8:16]
        if day not in days and len(days)<7:days.add(day);keep.add(file)
    for file in files+expired:
        if file not in keep and file.resolve().parent==folder:file.unlink()
