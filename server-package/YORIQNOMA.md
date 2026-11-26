# iHujjat serverda

Joyi: `~/ihujjat` (`asro-server`). Jarayonlar: `ihujjat-mini`, `ihujjat-bot`, `ihujjat-monitor` (pm2).

## Birinchi yoqish
FinCo (`mehnat-ai`, `asro-web`, `asro-bot`) iHujjatga aloqador emas, unga tegmang.

1. Mini App kerak bo'lsa, iHujjat uchun alohida domen oling va uni Cloudflare tunnelga qo'shing:
   domen → HTTP → `127.0.0.1:8765`. Domen bo'lmasa, bu qadamni o'tkazing: bot chat orqali ishlaydi.
2. Windows noutbukdagi eski iHujjat nusxasini to'xtating.
3. Eski botda 19-oktabrdan keyin o'zgarish bo'lgan bo'lsa, yangi bazani `~/ihujjat/runtime/` ga ko'chiring.
4. `bash ~/ihujjat/activate.sh`
5. Telegramda `/start` bosing, Mini App va Word yaratishni sinang.

## Kundalik buyruqlar
- Holat: `pm2 status`
- Jurnal: `pm2 logs ihujjat-bot --lines 50`
- Qayta yoqish: `pm2 restart ihujjat-bot ihujjat-mini ihujjat-monitor`
- Xatolar: `~/ihujjat/runtime/events.jsonl`

## Zaxira
Har soatda `~/ihujjat/runtime/backups/`, soat :15 da `/mnt/backup/asro/ihujjat/backups/` diskiga ko'chiriladi.
Ikkalasi bitta serverda. Muddat 7 kun.

## Tiklash
1. `pm2 stop ihujjat-bot ihujjat-mini ihujjat-monitor`
2. Joriy `runtime` nusxasini saqlang.
3. Zaxira ZIP ichidan `runtime/companies.sqlite3` ni oling, `~/ihujjat/runtime/` ga qo'ying, yonidagi `-wal` va `-shm` fayllarni o'chiring.
4. `python3 -I ~/ihujjat/configure.py ~/ihujjat/runtime`
5. `pm2 start ihujjat-mini ihujjat-bot ihujjat-monitor`
