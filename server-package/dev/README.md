# Joriy holat — 2026-10-14

Qolgan 41 ta ichki bo‘lim bir siklda qayta ishlangan. 259 ta yangi noyob manba
hujjati aniqlandi: 258 tasi yuklandi va Word generatoriga ulandi; 2538 sahifasi
HTTP 500 qaytarmoqda. Oldingi 150 sahifasi ham qayta tekshirishda HTTP 500 berdi.
Jami katalogda 670 hujjat, 668 ishlaydigan generator bor. 4 ta manba bo‘limi bo‘sh:
court.0.4, court.1.1, court.1.5, court.3.

`bulk.py` qolgan notarial, sud va korporativ bo‘limlar uchun sahifali menyularni
beradi. `bulk_catalog.json` barcha manba havolalari va katalog tarkibini saqlaydi.
`all_catalog.json`, `all_audit.json`, `cycle_status.json` umumiy tekshiruv natijalari.

13 ta yangi hujjatdagi tanlovlar qo‘llanadi. 9 ta notarial hujjatda shoxlarning
ichidagi maydonlar ham saqlanadi; faqat tanlangan shox chiqariladi. 259 manbasidagi
12-savol previewga ulanmagan; 16-savol davlat bo‘lsa xususiy ibora olib tashlanadi.
2084 sarlavhasidagi alohida notarius F.I.O. va idora raqami bo‘sh joylari Wordda
qo‘lda to‘ldiriladi. 189 dagi ikki avtomobil maydonlari mustaqil.

53 ta mahalliy test o‘tdi. 668 hujjat / 1421 sahifa Word PDF + Poppler orqali
render qilindi; avtomatik chegaralar/glyph/bo‘sh sahifa tekshiruvi xato topmadi.
132 hujjat / 296 sahifa qo‘lda vizual ko‘rildi; hamma sahifa qo‘lda ko‘rilmagan.
Namuna javoblari sintetik. Ko‘p qatorli qo‘shimcha jadvallar Wordda qo‘lda to‘ldiriladi.
Manba qonuniy dolzarbligi auditi, jonli Telegram sinovi, PDF berish va
Mini App bu yuklash sikliga kirmaydi. Ishga tushirish yo‘riqnomasi quyida.

## Hujjatlarim va kanal arxivi

Tasdiqlangan yangi hujjat avval doimiy SQLite bazasiga yoziladi va `HJ-2026-000001`
kabi noyob ID oladi. ID fayl nomi va Telegram captionida ham bor. Bazada Wordning
asl nusxasi, yaratilgan sana, egasining Telegram ID’si, shablon ID’si, javoblar va
firma/taraf nusxasi saqlanadi. Profil yoki shablon keyin o‘zgarsa eski Word
qayta yaratilmaydi va o‘zgarmaydi. Oldin ushbu funksiya yo‘q paytda tuzilgan
hujjatlar avtomatik tarixga qo‘shilmaydi.

📁 Hujjatlarim va `/history` har bir foydalanuvchining shaxsiy chatida faqat
uning hujjatlarini 5 tadan chiqaradi. Wordni yuklash avval kanaldagi saqlangan
xabarni copyMessage orqali yuboradi; kanal xabari yo‘q bo‘lsa saqlangan file_id,
u ham ishlamasa mahalliy Word nusxasi ishlatiladi. Har bir ko‘rish/yuklashda
hujjatning egasi tekshiriladi. Kanalga a’zo bo‘lish talab etilmaydi.

Owner paneli → 🗄 Arxiv kanali → Kanal ulash: -100… ID, @username yoki forward.
Botning kanal adminligi va can_post_messages huquqi tasdiqlashdan oldin va keyin
tekshiriladi. Kanalni o‘zgartirish eski arxivlangan hujjatning kanal/xabar manzilini
o‘zgartirmaydi. Adminlar kanalni bog‘lay olmaydi. Xabar captionida hujjat ID,
nom, tuzilgan vaqt, tanlangan firma/taraf, aniqlangan tomonlar nomi va tuzuvchi
Telegram ID bor. Firmaning bank rekvizitlari captionga alohida ko‘chirilmaydi.

Kanalga yuklash ishlamasa Word baribir saqlanadi va foydalanuvchiga beriladi.
Arxiv navbati Owner panelida, bittadan tasdiqlab qayta urinish mumkin. Tarmoq uzilsa
Telegram faylni olgan-olmaganini aniq bilish mumkin emas: bunday holatda kanalda
ID borligini tekshirish so‘raladi va avtomatik qayta yuklash qilinmaydi. Telegram
so‘rovini aynan bir marta yetkazish kafolati yo‘q. Tasdiqlangan kanal receipt bo‘lsa
bir hujjat qayta arxivlanmaydi. Generator tasdiqlashini takrorlash bitta request_key
uchun yangi ID/yozuv yaratmaydi. Foydalanuvchi qayta Yuklashni bossa fayl qayta yuboriladi.

Baza va asl Word nusxalari `generated_documents` jadvalida, runtime bazasi ichida;
ZIPdan tashqarida. Shuning uchun kanal bilan birga bazaning ham zaxirasi kerak.
Ulanish testida SINOV hujjati kanalga yuklanib, kanal xabaridan egasiga ko‘chirildi.
89 ta mahalliy test o‘tdi. `archive.py`, `test_archive.py`, `archive_check.json`.

## Admin orqali Word shablon qo‘shish

Admin paneli → ➕ Yangi shablon → nom → ichki bo‘lim → DOCX fayl → tekshirish →
✅ Shablonni qo‘shish. Faqat admin va ownerning shaxsiy chatida ishlaydi. Huquq
har bir qadamda va saqlash paytida qayta tekshiriladi. Tasdiqlashgacha fayl faqat
vaqtinchalik sessiyada; bekor qilinsa katalogga yozilmaydi. Sessiya 1 soat.

Wordda o‘zgaradigan joylar `{{Sotuvchi korxonaning nomi}}`, `{{Xaridorning STIR raqami}}`
kabi belgilanadi. Bir xil nom takrorlansa javob bir marta so‘raladi. `{{Telefon?}}`
maydoni ixtiyoriy va bo‘sh qoldirilishi mumkin. Belgilar oddiy abzats, jadval,
kolontitul, footnote/endnote matnida qo‘llanadi. Word bir nechta runlarga ajratgan
belgilar ham aniqlanadi. Hujjatning qolgan matni va formatlash XML qismlari saqlanadi.
Shablonning barcha o‘zgaruvchan joylarini admin o‘zi belgilaydi; oddiy tayyor
hujjatdagi ism/raqamlar taxminan avtomatik aniqlanmaydi.

5 MB gacha .docx, ko‘pi bilan 80 alohida maydon. Maydonsiz, buzilgan yoki makros/
embedded-program obyektli fayl rad etiladi. Admin “Wordni ko‘rish” bilan asl faylni
qayta ochib tekshirishi mumkin. Shablon saqlangach tegishli bo‘lim va qidiruvda
botni qayta boshlamasdan ko‘rinadi; to‘ldirish, tuzatish, tasdiqlash va Word olish
mavjud oqim bilan ishlaydi. Aniq rol/rekvizitli maydonlarga Firmalarim ham qo‘llanadi.

Admin panelidagi 📄 Shablon namunasi tugmasi `Admin_shablon_namunasi.docx` ni beradi.
Namuna va to‘ldirilgan nusxasi Word PDF + standart Poppler renderer bilan tekshirildi;
ikki hujjatning ikki sahifasi qo‘lda ko‘rildi. Namuna ro‘yxatga avtomatik qo‘shilmaydi.

Yangi shablonlar, asl DOCX va maydonlar mahalliy `custom_templates` SQLite jadvalida
saqlanadi; distributiv ZIPda foydalanuvchi yuklagan fayllar/baza bo‘lmaydi. Botni
ko‘chirganda mavjud `companies.sqlite3` bazasini alohida saqlang. `custom_templates.py`,
`template_upload.py`, `test_upload.py`. 79 ta mahalliy test o‘tdi; Telegram orqali
haqiqiy fayl yuklashning foydalanuvchi sinovi hali bajarilmagan.

## Yangi asosiy menyu va boshqaruv

Asosiy menyu ikki ustunda: 🔎 Qidiruv / 📂 Hujjatlar; 🏢 Firmalarim / 👤 Profil.
6 ta hujjat kategoriyasi 📂 Hujjatlar ichida, hammasi 2 ustunda. Ichki kategoriyalar
ham raqamlangan 2 ustunli tugmalar bilan chiqadi; uzun nomlar xabar matnida to‘liq
ko‘rsatiladi. Hujjat turi yuqorisidan Orqaga tugmasi Hujjatlar menyusiga qaytadi.

👤 Profil shaxsiy ma’lumotlar uchun: ism/F.I.Sh., telefon va o‘zingiz haqingizda.
Barchasi ixtiyoriy. Har bir maydon alohida kiritiladi, saqlashdan oldin tasdiqlanadi;
“Bo‘sh qoldirish” bilan o‘chirish ham mumkin. Shaxsiy profil ma’lumotlari firma
rekvizitlaridan alohida saqlanadi va hujjatga avtomatik qo‘yilmaydi. Profilni
kiritmasdan qidiruv va hujjatlarni to‘ldirish ishlaydi.

🛠 Admin paneli faqat admin va ownerga ko‘rinadi: umumiy firmalar/profillar soni,
hujjatlar katalogi holati. Shaxsiy rekvizitlarni ko‘rsatmaydi. 👑 Owner paneli
faqat ownerga ko‘rinadi: adminlarni ro‘yxatlash, ID bilan qo‘shish va tasdiqlab
olib tashlash. Admin oddiy foydalanuvchi yoki boshqa adminni admin qila olmaydi.
Owner hisobi Telegramdan o‘zini tayinlash orqali ochilmaydi; ishonchli mahalliy
sozlamada beriladi. Owner ID va adminlar mahalliy bazada doimiy saqlanadi.

Har bir boshqaruv so‘rovida yuboruvchining Telegram ID’si, shaxsiy chat va rol
qayta tekshiriladi. Tugmani yashirishdan tashqari bevosita callbacklarga ham
ruxsat nazorati bor. Eski tasdiqlash tugmalari amal qilmaydi. Rol olib tashlansa
keyingi so‘rovda huquq yopiladi. 72 ta mahalliy test o‘tdi. `accounts.py`, `test_accounts.py`, `menu_check.json`.

## Profil va firmalar

Asosiy menyuda 🏢 Firmalarim mustaqil bo‘lim. Firma qo‘shish: to‘liq nom va STIR
majburiy; manzil, bank, hisob raqami, MFO, OKED, rahbar, lavozim va telefon ixtiyoriy.
Saqlashdan oldin tekshirish/tuzatish oynasi chiqadi. Mavjud firma tahrirlanadi va
faqat tasdiqlanganda o‘chiriladi. Firmalar har bir shaxsiy Telegram chatiga tegishli;
boshqa foydalanuvchi firmasini ko‘rish yoki tahrirlash mumkin emas.

Rekvizitlar mahalliy `companies.sqlite3` da doimiy saqlanadi. Bot qayta ishga tushsa
ham firmalar qoladi. Ishlayotgan botning bazasi `work/telegram-runtime` da;
SQLite baza va token ZIPga qo‘shilmaydi. Qayta o‘rnatishda bu bazani saqlash kerak.

Firma bor va hujjatda unga mos maydonlar aniqlangan bo‘lsa, to‘ldirishdan oldin
firma va taraf tanlanadi: masalan, sotuvchi/xaridor, ijaraga beruvchi/oluvchi,
ish beruvchi, buyurtmachi/ijrochi. Firmani tanlamasdan ham davom etish mumkin.
To‘ldirilgan maydonlar qayta so‘ralmaydi; yakuniy tekshiruvda [Firmadan] bilan
ko‘rsatiladi va shu hujjat uchun tahrirlanadi. Bu firma profilini o‘zgartirmaydi.
Profilning keyingi tahriri boshlanib bo‘lgan hujjat javoblarini ham o‘zgartirmaydi.

296 hujjatdagi 400 taraf / 1653 maydon uchun aniq label asosidagi moslash
bor. Jismoniy shaxs, vakil, notarius, murojaat qilinayotgan tashkilot rahbari,
shartnoma predmeti va noaniq maydonlar profil bilan taxminan to‘ldirilmaydi.
Bo‘sh qolgan profil qiymati yoki moslashtirilmagan savol qo‘lda so‘raladi.
Firma ma’lumotlari tegishli shablon va tarafga mosligini foydalanuvchi tekshiradi.
Bu barcha hujjatlarning barcha rekvizitlarini avtomatik aniqlash degani emas.
`company_mapping_check.json` sintetik firma bilan barcha moslangan taraflar uchun
Word generatsiya tekshiruvini saqlaydi. 66 mahalliy test o‘tdi.

Botdagi hujjat va katalog kartochkalaridan barcha 🌐 Manba tugmalari olib tashlandi.
Manba URLlari ichki katalog va audit fayllarida saqlanadi.

## Qidiruv

🔎 Hujjat qidirish tugmasi va `/search` ishlaydi. So‘rovdan keyin natijalar 5 tadan
chiqadi; har birining bo‘lim yo‘li ko‘rsatiladi. Natijani ochish, ro‘yxatga qaytish
va mavjud savol-javob orqali hujjatni to‘ldirish mumkin. Yangi matn yangi qidiruvni
boshlaydi. `/cancel`, `/start`, `/menu` va asosiy menyu qidiruv holatini yopadi.

670 ta hujjat (ochilmayotgan 2 manba holati bilan) indekslangan; takroriy hujjat
natijada bir marta chiqadi. Nomga aniq moslik yuqorida, keyin nom/bo‘lim kalit
so‘zlari. Lotin/kirill, katta-kichik harflar va apostrof variantlari tenglashtiriladi.
`mashina`, `avto`, `avtomobil` → avtotransport; `contract`, `dogovor`, `kontrakt` →
shartnoma. So‘z boshi ham mos keladi (ijara → ijaraga). Nom/bo‘limda natija bo‘lmasa,
avval kichik imlo xatosi uchun yaqin moslik, keyin kamida ikki kalit so‘z bilan
hujjat matni tekshiriladi. Yaqin moslik va matndan topilgan natijalar belgilanadi.
Bu qidiruv ma’no bo‘yicha AI qidiruvi emas; kerakli mavzu uchun bir nechta aniq
kalit so‘z ishlating. Misol: `mehnat shartnomasi`, `mashina ijara`, `ko‘chmas mulk`.

So‘rov 2–120 belgi, ko‘pi bilan 8 so‘z. Qidiruv shaxsiy chatda ishlaydi; faol
hujjat to‘ldirishni avval yakunlash yoki bekor qilish kerak. Qidiruv holati chat
bo‘yicha ajratilgan, bir soatdan keyin tugaydi. Eski natija tugmalari rad etiladi.
Indeks bot ishga tushganda bir marta tuziladi; yangi hujjatlar qo‘shilganda botni
qayta ishga tushirish kerak. So‘rovlar tashqi AI yoki qidiruv xizmatiga yuborilmaydi.
7 ta qidiruv testi va jami 60 ta mahalliy test o‘tdi.
`search.py`, `test_search.py`, `search_check.json`. Telegram jonli sinovi yo‘q.

## Oldingi bosqichlar va ishga tushirish

# Hujjat bot

Python 3.10 yoki yangiroq versiya va python-docx kerak.
O‘rnatish: `python -m pip install -r requirements.txt`.

Tayyor: /start, /menu, oltita asosiy bo‘lim, barcha 31 ta bevosita ichki bo‘lim,
notarial va sud bo‘limlarining chuqurroq menyulari, qidirish tugmasi.
Orqaga tugmasi oldingi darajaga, asosiy menyu tugmasi boshlang‘ich menyuga qaytaradi.
Menyu manbasi: https://yurxizmat.uz/uz/category/contracts (2026-10-14 tekshirildi).
Yuridik shaxslarga oid shartnomalar: jonli brauzerda tekshirilgan 5 sahifadan
85 ta noyob hujjat. Har birining matni va savollari JSON shablon sifatida saqlandi.
Bot ro‘yxatni 5 tadan, jami 17 sahifada ko‘rsatadi. 85 ta hujjat uchun savol-javob,
tekshirish, tuzatish va tasdiqlashdan keyin Word tayyorlash ulangan.
Foydalanuvchiga PDF chiqarish hali ulanmagan. Bo‘limlar keyingi bosqichlarda to‘ldirilgan.

Ko‘chmas mulkka oid shartnomalar: bir sahifadagi 15 ta hujjat ham ulangan.
Ular botda 3 sahifada ko‘rsatiladi. Umrboqiy ta’minlash, qurilishda ulush bilan
ishtirok, ijara, rieltorlik, oldi-sotdi va boshqa manba namunalari mavjud.
Jami ikki bo‘limda 100 ta noyob hujjat shabloni bor.
Manba: https://yurxizmat.uz/uz/category/real-estate-contracts.

## Ishga tushirish

BotFather orqali alohida yangi bot yarating. Tokenni chatga yoki kodga yozmang.
PowerShell orqali shu papkada:

```powershell
$secureToken = Read-Host 'Bot tokeni' -AsSecureString
$env:TELEGRAM_BOT_TOKEN = [System.Net.NetworkCredential]::new('', $secureToken).Password
try { python -X utf8 -B bot.py } finally { Remove-Item Env:TELEGRAM_BOT_TOKEN }
```

Telegramda botga /start yuboring. Bitta token uchun faqat bitta jarayon ishlating.
Ctrl+C botni to‘xtatadi. Bu dastur mavjud webhookni o‘chirmaydi.
Token kiritilmagan va Telegram bilan jonli tekshiruv hali o‘tkazilmagan.

## Birinchi shartnoma

Shartnomalar → Yuridik shaxslarga oid shartnomalar → 1 → Shartnomani to‘ldirish.
Manba: https://yurxizmat.uz/uz/document/2703. Bu shirkat tomonidan ko‘p qavatli
uy yerto‘lasini ijaraga berish namunasi, umumiy noturar joy ijarasi emas.
Manba matni va uning 2.3 dan 2.6 ga o‘tuvchi raqamlashi saqlangan;
bu funksional moslashtirish, amaldagi qonunchilik bo‘yicha yuridik audit emas.

30 ta manba maydoni 28 ta savol bilan to‘ldiriladi: rahbar F.I.Sh. takrorlari
avtomatik qo‘yiladi. STIR, MFO, OKED, hisob raqami uzunligi, sana, musbat maydon
va narx, to‘lov kuni tekshiriladi; bu tashkilotning haqiqiyligini tekshirish emas.
Qo‘shimcha shartlarni “Bo‘sh qoldirish” orqali o‘tkazish mumkin.
Javoblar ko‘rsatiladi, raqami bo‘yicha tuzatiladi va faqat foydalanuvchi
“Tasdiqlash va Word olish”ni bosganda hujjat shaxsiy chatga yuboriladi.
Shartnoma matni kirill yozuvida qolgan, foydalanuvchi javoblari yozuvi o‘zgartirilmaydi.

Javoblar faqat operativ xotirada: 1 soatdan keyin yoki qayta ishga tushirishda yo‘qoladi.
/cancel yoki /start javoblarni o‘chiradi. Hujjat diskka saqlanmaydi; Telegramga yuboriladi.
Telegram yozishmalari bot xotirasidan mustaqil ravishda Telegramda qoladi.

Offline test: `python -X utf8 -B -m unittest discover -v`.

Tekshiruv holati: savol-javob, tuzatish, tasdiqlash, foydalanuvchilarni ajratish,
eskirgan tugmalar va ko‘p shartnomali adapter offline tekshirildi.
85 shablon uchun sun’iy javoblar bilan Word yaratish va manba matnining
eksportda tartib bilan saqlanishi tekshirildi. Natijalar: `legal_audit.json`.
Ko‘chmas mulkning barcha 15 shabloni ham xuddi shu tartibda tekshirildi:
`estate_audit.json`. Ijara 25-son hujjatining uchta tanlov savoli uchun barcha
8 kombinatsiya tekshirildi. Manba formasidagi 30-savol matnga ulanmagan va
2.4-band manba previewda yo‘q: bot bu bandni taxmin bilan qo‘shmaydi.
Umumiy shablonlarda aniq taniladigan STIR/MFO/OKED/hisob raqami va shartnoma
sanasi tekshiriladi. Boshqa maydonlarda hozircha matn uzunligi/bo‘shligi tekshiriladi;
har bir shartnomaning barcha sonli shartlari va sanalar oralig‘i alohida audit qilinmagan.
2026-10-14: Microsoft Word orqali 410 hujjatning 1016 sahifasi render qilindi.
Avtomatik tekshiruvda bo‘sh sahifa, sahifa tashqarisidagi matn va buzilgan belgi
aniqlanmadi. 114 hujjatning barcha 274 sahifasi qo‘lda vizual ko‘rildi. Qolganlari
faqat render va avtomatik tekshiruvdan o‘tdi. Natija: `visual_check.json`.
Sahifalar soni javoblar va Word versiyasiga qarab o‘zgaradi. Telegram jonli sinovi bajarilmagan.

Yangi hujjatlar `template_engine.py` orqali ishlaydi: har safar bot kodi qayta
yozilmaydi. Maxsus tanlovlar alohida moslashtiriladi. Boshqa Codex modulini ulash
uchun `integration.md`ga qarang. Manba moslashtirish qaydlari `source_notes.md`da.

Barcha testlar: `python -X utf8 -B -m unittest discover -v` (49 ta test).
Ko‘chmas mulk generatorlarini qayta tekshirish:
`python -X utf8 -B verify_templates.py --catalog estate_catalog.json --output estate_audit.json`.

Avtotransport bo‘limi: Shartnomalar → Avtotransportlarga oid shartnomalar.
Saytdagi 3 namuna (2617, 2548, 2512) umumiy savol-javob va Word generatoriga ulangan.
Natijalar: `auto_audit.json`; yangi hujjatlarning barcha 9 sahifasi vizual ko‘rildi.

Mahsulot sotish, xizmat ko‘rsatish va ishlarni bajarish bo‘limi: 33 kartochka,
32 generator. 150-son sanatoriy namunasining sahifasi HTTP 500 qaytardi;
u faqat manba havolasi bilan ko‘rsatiladi va Word olish tugmasi yo‘q.
32 generator manba matni tartibi bilan tekshirildi: `services_audit.json`.
Ularning 136 sahifasi render va avtomatik tekshiruvdan o‘tdi; 4 hujjatning
20 sahifasi qo‘lda ko‘rildi. 1289-son shartnoma rekvizitlari bitta sahifada saqlanadi.
Manba formasida maydoni bo‘lmagan mahsulot/ilova jadvallari hozircha bo‘sh
saqlanadi va Wordda qo‘lda to‘ldiriladi; bot ularni hisoblamaydi.

Boshqa turdagi shartnomalar: 13 namuna, hammasi savol-javob va Word olishga
ulangandir. `other_catalog.json` va `other_audit.json`. Barcha 48 sahifa render
va avtomatik tekshiruvdan o‘tdi; 3 hujjatning 8 sahifasi qo‘lda ko‘rildi.
26-son qarz namunasining oxirgi imzolari birga saqlanadi. Jonli Telegram sinovi bajarilmagan.

Kelishuvlar: 6 namuna umumiy savol-javob va Word olishga ulangan.
`agreements_catalog.json`, `agreements_audit.json`. Yangi 11 sahifaning
hammasi render, avtomatik va qo‘lda vizual tekshiruvdan o‘tdi.

Bitimlar: 5 namuna umumiy savol-javob va Word olishga ulangan.
`deals_catalog.json`, `deals_audit.json`. Barcha yangi 19 sahifa render,
avtomatik va qo‘lda vizual tekshiruvdan o‘tdi. Jonli Telegram sinovi bajarilmagan.

Ishonchnomalar: tashkilot tomonidan avtomobilni rasmiylashtirish uchun xodimga
beriladigan 266-son namuna (19 savol) ulangan. `powers_catalog.json`,
`powers_audit.json`. Bir sahifa render va qo‘lda vizual tekshiruvdan o‘tdi.
Shartnomalar menyusining barcha 8 bo‘limi ulangan; 150-son manba hanuz mavjud emas.

Arizalar → Yuridik shaxslarga oid arizalar: saytdagi 9 namuna ulangan.
Ularning ikkitasi (1133,1115) manbada shartnoma deb nomlangan; nomi saqlangan.
7 ariza fayli `Ariza_<id>.docx`,2 shartnoma `Shartnoma_<id>.docx` sifatida beriladi.
`applications_legal_catalog.json`, `applications_legal_audit.json`. Barcha yangi
20 sahifa render va qo‘lda vizual tekshiruvdan o‘tdi. 1115 rekvizitlari birga saqlanadi.

Arizalar → Jismoniy shaxslarga oid arizalar:5 namuna ulangan.
`applications_individual_catalog.json`, `applications_individual_audit.json`.
Barcha5 sahifa render va qo‘lda vizual ko‘rildi. 297 hujjatlar ro‘yxati va296
oila a’zolari jadvali manbada forma maydoniga ulanmagan; Wordda qo‘lda to‘ldiriladi.
Telegram jonli sinovi bajarilmagan.

Arizalar → Bolalarga oid arizalar: joriy katalogdagi47 namuna ulangan.
`applications_kids_catalog.json`, `applications_kids_audit.json`. Ariza, buyruq,
ma’lumotnoma va iltimosnoma fayllari turiga mos nomlanadi. 47 hujjatning57
sahifasi render va avtomatik tekshiruvdan o‘tdi;6 hujjatning9 sahifasi qo‘lda
ko‘rildi. Manbada maydoni yo‘q kataklar Wordda qo‘lda to‘ldiriladi.
Telegram jonli sinovi bajarilmagan; manbalarning yuridik dolzarbligi audit qilinmagan.

Arizalar → Iltimosnomalar:5 namuna ulangan, fayllar `Iltimosnoma_<id>.docx`.
`petitions_catalog.json`, `petitions_audit.json`. Barcha5 sahifa render va qo‘lda
vizual ko‘rildi. Arizalar menyusining barcha4 bo‘limi ulangan. Jonli Telegram sinovi bajarilmagan.

Shaxsiy tarkib → Arizalar:6 namuna ulangan. Manbada2167 va1895 buyruqlar
shu katalogda joylashtirilgan; fayllar `Buyruq_<id>.docx`, qolganlari `Ariza_<id>.docx`.
`personnel_applications_catalog.json`, `personnel_applications_audit.json`. Barcha
7 sahifa render va qo‘lda vizual ko‘rildi. Manba matnidagi takrorlar saqlangan.
Telegram jonli sinovi bajarilmagan.

Shaxsiy tarkib → Bildirgilar:2 namuna ulangan;fayllar `Bildirishnoma_<id>.docx`.
`notifications_catalog.json`, `notifications_audit.json`. Barcha2 sahifa render
va qo‘lda vizual ko‘rildi. 148 formasidagi4,6 maydonlar previewga ulanmagan;
bot so‘ramaydi va kartochkada cheklovni ko‘rsatadi. Jonli Telegram sinovi bajarilmagan.

Shaxsiy tarkib → Buyruqlar: joriy katalogdagi136 namuna ulangan;
fayllar `Buyruq_<id>.docx`. `commands_catalog.json`, `commands_audit.json`.
136 hujjatning147 sahifasi render va avtomatik tekshiruvdan o‘tdi;8 hujjatning
8 sahifasi qo‘lda ko‘rildi. Maydoni yo‘q manba kataklari qo‘lda to‘ldiriladi.
Telegram jonli sinovi va manba matnining yuridik dolzarbligi auditi bajarilmagan.

Shaxsiy tarkib → Dalolatnomalar:12 namuna ulangan; `Dalolatnoma_<id>.docx`.
`acts_catalog.json`, `acts_audit.json`. Barcha14 sahifa render va qo‘lda vizual
ko‘rildi. Manbada forma maydoni yo‘q mol-mulk va boshqa jadvallar Wordda qo‘lda
to‘ldiriladi. Jonli Telegram sinovi bajarilmagan.

Shaxsiy tarkib → Kelishuvlar va shartnomalar:8 namuna ulangan;
2 fayl `Kelishuv_<id>.docx`,6 fayl `Shartnoma_<id>.docx`.
`personnel_agreements_catalog.json`, `personnel_agreements_audit.json`.
Barcha13 sahifa render va qo‘lda vizual ko‘rildi. Jonli Telegram sinovi bajarilmagan.

Shaxsiy tarkib → Boshqa turdagi hujjatlar:11 namuna ulangan,fayllar turiga
mos nomlanadi. `personnel_other_catalog.json`, `personnel_other_audit.json`.
Barcha18 sahifa render va qo‘lda vizual ko‘rildi. 191 keng ta’til jadvali albom
sahifada beriladi. Jadvaldagi bitta manba qatori to‘ldiriladi; ko‘p xodimli
jadval va yig‘ma jildning yangi qatorlari hozircha Wordda qo‘lda qo‘shiladi.
Shaxsiy tarkibning barcha6 bo‘limi ulangan. Jonli Telegram sinovi bajarilmagan.

Notarial hujjatlar → Arizalar → Meros va vasiyatnoma:7 namuna ulangan.
`notarial_inheritance_catalog.json`, `notarial_inheritance_audit.json`.
Barcha9 sahifa render va qo‘lda vizual ko‘rildi; fayllar `Ariza_<id>.docx`.
Bu bot namunani to‘ldiradi; notarial tasdiqlash yozuvlari va imzolarni
haqiqiy deb tasdiqlamaydi. Jonli Telegram sinovi bajarilmagan.

Notarial hujjatlar → Arizalar → Ko‘chmas mulkni rasmiylashtirish:2 namuna
ulangandir. `notarial_registration_catalog.json`, `notarial_registration_audit.json`.
Barcha2 sahifa render va qo‘lda vizual ko‘rildi. Fayllar `Ariza_<id>.docx`.
Notarial yozuvlar manba namunasi; haqiqiy tasdiqlashni bildirmaydi. Jonli Telegram sinovi yo‘q.

## Mahalliy Telegram ulanishi

2026-10-14: @Hujjatlarimuzbot uchun getMe muvaffaqiyatli. Alohida mahalliy
fon jarayoni `run_local.py` orqali polling bilan ishlaydi. `start-background.ps1`
Windows foydalanuvchisiga bog‘langan DPAPI tokenini o‘qiydi; token kodga, ZIPga
va buyruq argumentlariga yozilmaydi. Token fayli shu loyiha `work/telegram-runtime`
papkasida, distributivdan tashqarida. Boshqa kompyuter/akkauntga DPAPI fayli bilan
ko‘chirish ishlamaydi; o‘sha yerda token alohida sozlanadi.

Qayta boshlash: `start-background.ps1 -RuntimeDir <shu loyiha work/telegram-runtime yo‘li> -PythonPath <python.exe yo‘li>`.
Jarayon `runtime.json` da PID, bot username va oxirgi muvaffaqiyatli polling vaqtini
saqlaydi. `process.lock` ikkinchi mahalliy nusxaning boshlanishiga yo‘l qo‘ymaydi.
Kompyuter yoki internet o‘chsa bot ishlamaydi; Windows avtomatik ishga tushirish va
serverga joylash hali sozlanmagan. Foydalanuvchining /start, qidiruv va Word olish
jonli sinovi alohida tekshirilishi kerak.

Owner paneli ko‘rinishi uchun to‘g‘ri Telegram foydalanuvchi ID kerak: /id yoki Profil orqali tekshiring. /owner va /admin to‘g‘ridan-to‘g‘ri panellarni ochadi, huquq tekshiruvi saqlanadi. Owner o‘zgarsa eski owner huquqi keyingi so‘rovdan bekor bo‘ladi.

Hisobim: har foydalanuvchiga bir marta 5 bepul yangi Word; keyin har biri
1000 Ucoin. 1 Ucoin = 1 so‘m. Hisob faqat muvaffaqiyatli yuborishdan so‘ng
ayriladi. Oldingi hujjatni qayta yuklash bepul. Yuborish xatosida rezerv
bo‘shaydi; runner qayta ishga tushganda qolgan rezervlar ham bo‘shaydi.
Owner panelidagi balans adminlari orqali oddiy adminga alohida ruxsat beriladi.
Faqat owner/maxsus admin foydalanuvchi ID, summa va izoh bilan qo‘lda hisob
to‘ldiradi; tasdiqlashdan oldin haqiqiy to‘lovni o‘zi tekshiradi. To‘lov tizimi
bilan avtomatik integratsiya yo‘q. Ledgerda har bir qo‘shish va yechish saqlanadi.

Ommaviy xabar: Owner paneli → Xabar ruxsatlari orqali admin uchun alohida
ruxsat beriladi. Owner ham yubora oladi. Admin paneli → Ommaviy xabar:
1–4000 belgili matn, namuna va qabul qiluvchilar soni, so‘ng tasdiqlash.
Qabul qiluvchilar bot bilan muloqot qilgan va wallets ro‘yxatida qayd etilgan
foydalanuvchilardir. Yuborish holati alohida ko‘rsatiladi. Bloklaganlarga
yuborish xatosi qayd etiladi; noma’lum natijalar avtomatik takrorlanmaydi.
Ruxsat olib tashlansa navbatdagi jo‘natishlar bekor qilinadi. Adminlikdan
olib tashlab qayta qo‘shish avvalgi ommaviy xabar ruxsatini tiklamaydi.

Mini App: hujjat kartasida “To‘ldirish” bosilgach, “Mini App orqali” yoki
“Bot orqali” tanlovi chiqadi. Asosiy menyuda alohida sinov tugmasi yo‘q.
Mini App URL’dagi template parametri bilan tanlangan tayyor shablonni ochadi;
server har bir request_id ni egasi va template_id ga bog‘laydi. Firma, taraf,
maydonlar, ixtiyoriylik va variantli savollar shu shablondan olinadi. Mahalliy
va admin yuklagan tayyor Word shablonlar mavjud generatorlar orqali yaratiladi.
Eski mini_requests yozuvlari template_id bo‘lmasa 2703 sifatida o‘qiladi.

Shaxs Telegram initData HMAC imzosi va bir soatlik amal qilish muddati orqali
tekshiriladi. Brauzerga token berilmaydi. HTTP server faqat 127.0.0.1:8765 ni
 tinglaydi. Word so‘rovini mini_requests navbatidan yagona polling bot bajaradi.
Bir request_id uchun takroriy tasdiq yangi Word yoki yechim yaratmaydi.
Narx: mavjud 5 bepul hujjat, keyin 1000 Ucoin, faqat muvaffaqiyatli yuborilgach.

Noutbukda mini_server.py uchun start-miniapp.ps1 ishlatiladi. Alohida rasmiy
cloudflared dasturi `tunnel --url http://127.0.0.1:8765` bilan ishga tushiriladi.
Tekshirilgan HTTPS manzil access_settings.miniapp_url ga saqlanadi. Quick Tunnel
manzili qayta ishga tushganda o‘zgarishi mumkin: yangi URL sozlanib, botdagi
hujjat kartasidan tanlov qayta ochiladi. Bot, server va tunnel ishlab turishi
kerak. Noutbuk o‘chsa yoki uxlasa xizmat to‘xtaydi.
/?preview=1 faqat ommaviy bo‘sh ijara shakli ko‘rinishini ochadi; shaxsiy ma’lumot
va Word yaratish imkoniyatini bermaydi. Tahrir brauzer yopilganda saqlanmaydi.
Kengaytirilgan umumiy Mini App va reklama bo‘limlari bu qismga kirmaydi.

Maxsus bo‘lim: asosiy menyu → Maxsus bo‘lim → kirish so‘rovi. Owner panelida
“Maxsus adminlar” orqali tasdiqlovchi admin tayinlanadi. Owner/tayinlangan admin
“Maxsus kirishlar” orqali so‘rovni tasdiqlaydi yoki ruxsatni bekor qiladi. Oddiy
admin kirish bera olmaydi; adminlikdan chiqarish delegatsiyani ham olib tashlaydi.
Tasdiqlangan foydalanuvchi uchun doimiy/bir martalik xizmat shartnomalari bepul:
Ucoin ham, beshta bepul imkoniyat ham sarflanmaydi. Wordlar umumiy arxiv va
Hujjatlarimga saqlanadi. Ruxsat ochishda va generatsiya paytida tekshiriladi.

Maxsus generator, tashkilotlarning yopiq rekvizitlari va shablonlar distributivga
kirmaydi: ular runtime/special-engine va runtime/special-config.json da turadi.
Config engine_root hamda db_path ni ko‘rsatadi. Raqamlash asl botning bir xil
SQLite bazasi orqali bajariladi: ikki alohida counter nusxasi ishlatilmaydi.
Shu sabab xizmat boshqa serverga ko‘chirilsa, ikkala bot uchun raqamlash bazasi
birgalikda ko‘chirilishi yoki bitta raqamlash xizmatiga o‘tkazilishi kerak.
Sinovlar faqat alohida rehearsal bazada bajariladi. Asl shablonlar o‘zgartirilmagan;
maxsus generatorning nusxasida shrift, bo‘sh satr, sana va rekvizit joylashuvi
yaxshilangan. Shartnomaning huquqiy bandlari alohida kelishuvsiz qayta yozilmagan.

Buyurtmachi rekvizitlarini matndan ajratish: Maxsus shartnoma Mini App shakli
tepasidagi katta matn maydoniga saytdan yoki tayyor rekvizitlardan nusxa qo‘yiladi.
“Rekvizitlarni ajratish” tugmasi nom, STIR, manzil, rahbar, telefon, bank, hisob
raqami va MFOni aniq belgilar bo‘yicha ajratadi. Manbada yo‘q qiymatlar taxmin
qilinmaydi. Ta’sischi, JSHSHIR, IFUT va ustav fondi rekvizit o‘rniga olinmaydi.
Matn 20 000 belgigacha; tashqi AI/saytga uzatilmaydi, bazaga saqlanmaydi va
logga yozilmaydi. Ajratish hujjat yaratmaydi, raqam yoki haq hisoblamaydi.
Faqat foydalanuvchining o‘z, amal qilayotgan maxsus sessiyasida ishlaydi.
Avval kiritilgan qiymatlar farq qilsa, almashtirish uchun tasdiq so‘raladi.
Bekor qilinganda oldingi qiymatlar qoladi, bo‘sh maydonlar to‘ldiriladi.
Barcha qiymatlar qo‘lda tahrirlanadi. Maxsus buyurtmachi uchun Firmalarim
avtomatik to‘ldirishi qo‘llanmaydi; ijrochi tashkilot tanlovi alohida qoladi.

Maxsus bo‘lim ketma-ketligi: Doimiy/Bir martalik → shablonlar ro‘yxati →
shablon kartasi → To‘ldirish → Mini App/Bot → ijrochi firma → mijoz rekvizitlari.
Hozir haqiqiy ikkita shablon bor: buxgalteriya xizmati va hisobni qayta tiklash.
Firmalar shablon ro‘yxatida ko‘rsatilmaydi. sp_r/sp_o identifikatorlari firmaga
bog‘lanmagan shablonlardir; sp_r_1 kabi eski identifikatorlar ham ishlaydi.
Mini App firma tanlanmaguncha mijoz shaklini ochmaydi va server ham tanlovsiz
Word yaratishni qabul qilmaydi. Firma rekvizitlari tanlovdan keyin ko‘rsatiladi.
Bot usulida ham firma birinchi savoldan oldin tanlanadi, yakuniy tekshiruvdan
uni almashtirish mumkin. Buyurtmachi ma’lumotlari ijrochi rekvizitlari bilan
aralashtirilmaydi. Bir martalikning avvalgi ijrochi cheklovi saqlangan.
