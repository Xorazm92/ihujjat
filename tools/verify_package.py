import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
manifest=json.loads((root/'TRANSFER-MANIFEST.json').read_text(encoding='utf8'))
for name,expected in manifest['files'].items():
    path=(root/name).resolve()
    if not path.is_relative_to(root):raise ValueError('Unsafe package path')
    # Runtime databases/configuration change after first setup and normal use.
    mutable=name in {'work/ihujjat-runtime/companies.sqlite3','work/ihujjat-runtime/special-numbering.sqlite3','work/ihujjat-runtime/special-config.json','work/ihujjat-runtime/operations-config.json','work/ihujjat-runtime/privacy-config.json'} or name.startswith(('work/ihujjat-runtime/backups/','work/ihujjat-runtime/special-generated/'))
    if mutable and (root/'work/ihujjat-runtime/setup-initialized.txt').exists():continue
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Package checksum mismatch: '+name)
print('Package file checksums verified.')
