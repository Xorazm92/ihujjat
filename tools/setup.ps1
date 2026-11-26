$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$runtime=Join-Path $root 'work/ihujjat-runtime'
$python=Join-Path $PSScriptRoot 'python/python.exe'
& $python -B (Join-Path $PSScriptRoot 'verify_package.py') $root
if($LASTEXITCODE -ne 0){throw 'Package verification failed'}
Set-Content -LiteralPath (Join-Path $runtime 'setup-initialized.txt') -Value 'Runtime paths may now be changed by setup.' -Encoding ascii
& $python -B (Join-Path $PSScriptRoot 'configure_paths.py') $root
if($LASTEXITCODE -ne 0){throw 'Path setup failed'}
Write-Output 'iHujjat: yangi Windows hisobiga tokenni qayta sozlash.'
$secret=Read-Host 'Bot tokenini kiriting (ekranda korinmaydi)' -AsSecureString
$oldToken=$env:TELEGRAM_BOT_TOKEN
$env:TELEGRAM_BOT_TOKEN=[Net.NetworkCredential]::new('',$secret).Password
try {
    & $python -B (Join-Path $PSScriptRoot 'verify_token.py')
    if($LASTEXITCODE -ne 0){throw 'Token verification failed; token was not saved'}
    ConvertFrom-SecureString $secret|Set-Content -LiteralPath (Join-Path $runtime 'token.dpapi') -Encoding utf8
} finally {$env:TELEGRAM_BOT_TOKEN=$oldToken;$secret=$null}
Write-Output 'DIQQAT: ikkita noutbukda bitta botni bir vaqtda yoqmang.'
Write-Output 'Maxsus raqamlash umumiy bazadan olingan. Eski FinCo bot ham shu hisoblagichlardan foydalansa, uni ham yangi nusxadan alohida ishlatmang.'
$answer=Read-Host 'Eski iHujjat va umumiy raqamlashdan foydalanuvchi eski botlar toxtatilgan bolsa STOPPED deb yozing. Aks holda Enter bosing'
if($answer -ceq 'STOPPED'){
    @{confirmed_at=[DateTime]::UtcNow.ToString('o');old_instances_stopped=$true}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $runtime 'handoff-confirmation.json') -Encoding utf8
    Write-Output 'Sozlash tugadi. Endi 2-ISHGA-TUSHIRISH.cmd faylini bosing.'
}else{Write-Output 'Bot ishga tushirilmadi. Eski nusxalar toxtagach 1-SOZLASH.cmd ni qayta oching.'}
