# Manba shablonlar haqida

Manba: https://yurxizmat.uz/uz/category/for-juridical-contracts.
2026-10-14 kuni brauzerda 5 sahifa tekshirildi, hujjat identifikatori bo‘yicha
85 ta noyob yozuv olindi. Har bir hujjatning URL va original nomi
`legal_catalog.json`da. Matn, formadagi savollar va original HTML `templates/`da.
Bu sayt namunalarini botga moslashtirish; amaldagi huquqiy talablarning auditi emas.

Bir xil tavsifli takroriy maydonlar bir marta so‘raladi. Manba formasida bor,
lekin matnga ulanmagan maydonlar avtomatik so‘ralmaydi. Manba matnida bor,
formada yo‘q maydonlar matndagi tavsif bo‘yicha so‘raladi. Bularning identifikatorlari
har bir shablon uchun `legal_audit.json`da qayd etilgan.

54-son hujjatda ikkita maxsus tanlov bor. Manba formasidagi 17-savol Nizom/Ustav
tanlovini beradi, ammo original preview kirish qismida bu qiymat yo‘q.
Bot tanlangan qiymatni aynan shu bo‘sh asoslantiruvchi hujjat joyiga qo‘yadi.
39-savol bo‘yicha faqat tanlangan to‘lov usulining manbadagi matni chiqariladi;
yashirin boshqa variantlar hujjatga tushmaydi. Bu moslashtirish alohida testlangan.

Birinchi 2703-son hujjat shirkatning yerto‘la ijarasi uchun; uning maxsus tavsifi
botda ko‘rsatiladi. Manbadagi band raqamlari va qonunlarga havolalar saqlangan.
Hujjatlardagi qo‘shimcha ilovalar yoki imzolash uchun qoldirilgan chiziqlarni
avtomatik to‘ldirish taxmin qilinmaydi.

100 hujjat Microsoft Word orqali render va avtomatik sahifa tekshiruvidan o‘tdi.
11 hujjatning 94 sahifasi qo‘lda vizual ko‘rildi; umumiy render 493 sahifa.
Ko‘k sarlavha chizig‘i, ortiqcha bo‘sh sahifalar, to‘ldirilmay qolgan maydonlar
va rekvizitlar bo‘linishi tuzatildi. Keng ilova jadvallari A4 albom sahifaga o‘tkazildi.
Bu yuridik audit emas. Jonli Telegram sinovi bajarilmagan. `visual_check.json`ga qarang. Bu cheklovlar audit yozuvlarida ham ko‘rsatilgan.

Ko‘chmas mulk bo‘limi ham 2026-10-14 kuni jonli brauzerda ko‘rildi:
https://yurxizmat.uz/uz/category/real-estate-contracts.
Unda 15 ta hujjat va qo‘shimcha sahifalash yo‘q. Identifikatorlar va manbalar
`estate_catalog.json`da, offline natijalar `estate_audit.json`da saqlangan.

25-son ijara hujjatida 27, 33, 36-savollarning variantlari aniq tanlovlar sifatida
so‘raladi. Hujjatga bir vaqtda faqat tanlangan variant yoziladi. Manba formasidagi
30-savolning variantlari esa matnga ulanmagan; original previewda 2.4-band yo‘q.
Bot yangi band yozmaydi va bu savolni so‘ramaydi. Manba matnida uchraydigan
raqamlash hamda mazmun shu cheklov bilan saqlanadi; kartochkada foydalanuvchiga
2.4-band yo‘qligi ko‘rsatiladi.

Ko‘chmas mulkning 15 generatori va ijara tanlovlarining 8 kombinatsiyasi offline
tekshirildi. Vizual tekshiruv qamrovi yuqorida ko‘rsatilgan; jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/contracts-for-auto bo‘limidagi
3 hujjat to‘liq HTML preview va forma maydonlari bilan olindi.
2617: 24 savol; 2548: 28 savol; 2512: 23 savol.
2548 formasidagi 33-maydon (ijara beruvchining boshqa majburiyatlari) previewda
yo‘q. U so‘ralmaydi; manba previewda takrorlangan 35-maydon aynan saqlangan.
Manba raqamlashi va xatolari taxmin bilan o‘zgartirilmagan.
Uchala hujjatning matn ketma-ketligi, maydonlar almashtirilishi, tasdiqlash orqali
Word olish oqimi tekshirildi. Barcha 9 sahifa Word orqali render va qo‘lda
vizual tekshiruvdan o‘tdi. Jami 103 hujjat, 502 sahifa render qilingan;
14 hujjatning 103 sahifasi qo‘lda ko‘rilgan. Telegram jonli sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/services-contract katalogining
ikkala sahifasidan 33 namuna olindi. 150 sahifasi takroriy so‘rovda HTTP 500
qaytardi, matni taxmin bilan yaratilmagan. Qolgan 32 preview va forma saqlandi.
2507, 1289, 48 namunalarida formadagi ayrim savollar previewda yo‘q; ular
so‘ralmaydi. 48, 30, 22 namunalaridagi formasiz markerlar previewdagi tavsifi
bilan so‘raladi. Manbadagi band raqamlari, takrorlar va bo‘sh mahsulot/ilova
jadvallari saqlangan. Bunday jadvallar Wordda qo‘lda to‘ldiriladi.
32 namunadagi barcha maydonlar va tasdiqlash oqimi, manba matni ketma-ketligi
tekshirildi. 136 sahifa avtomatik tekshirildi; 2636,1289,831,152 namunalarining
20 sahifasi qo‘lda ko‘rildi. 1289 rekvizitlarining bo‘linishi tuzatildi.
Umumiy holat: 135 generator, 638 sahifa render; 18 hujjatning 123 sahifasi
qo‘lda ko‘rilgan. Telegram jonli sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/other-types-of-contracts bo‘limining
13 namunasi HTML preview va forma bilan olindi. 26-son qarz namunasida
27,37 forma maydonlari previewda yo‘q; ular so‘ralmaydi. Formasiz markerlar
previewdagi tavsifi bilan tiklandi. Manba matni va raqamlashi saqlangan.
13 generator va tasdiqlash oqimi offline tekshirildi; 48 sahifa Wordda render
va avtomatik tekshiruvdan o‘tdi. 2517,37,26 namunalarining 8 sahifasi qo‘lda
ko‘rildi. 26 oxirgi imzo paragraflari birga saqlanadigan qilindi.
Umumiy: 148 generator, 686 sahifa; 21 hujjatning 131 sahifasi qo‘lda ko‘rilgan.

2026-10-14: https://yurxizmat.uz/uz/category/agreements bo‘limidagi 6 namuna
HTML preview va forma bilan olindi. 1149 formasidagi 41-maydon previewga
ulanmagan va so‘ralmaydi. 1148 previewda ikki tarafning ayrim rekvizitlari bir
marker bilan takrorlangan: manba mapping saqlangan, qiymat bir xil qo‘yiladi.
215 manba tablari matnlar yopishib qolmasligi uchun satr uzilishi bilan beriladi.
Yangi 11 sahifaning hammasi qo‘lda ko‘rildi; umumiy 154 generator,697 render
sahifa,27 hujjatning142 sahifasi qo‘lda ko‘rilgan. Telegram jonli sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/deals bo‘limidagi 5 namuna
HTML preview va forma bilan olindi. Hamma forma maydonlari previewda topildi,
maxsus radio variantlari yo‘q. Manba matni va band raqamlari saqlangan.
5 generatorning barcha maydonlari, tasdiqlash oqimi va matn ketma-ketligi
tekshirildi. Barcha yangi 19 sahifa Wordda render va qo‘lda vizual ko‘rildi.
Umumiy:159 generator,716 sahifa;32 hujjatning161 sahifasi qo‘lda ko‘rilgan.

2026-10-14: https://yurxizmat.uz/uz/category/power-of-attorneys bo‘limida
bitta namuna bor:266. Tashkilot avtomobilini rasmiylashtirish vakolatlari beriladi;
bu umumiy cheklanmagan vakolatnoma emas. Manbaning barcha maydonlari previewda
bor;19 savol, maxsus radio yo‘q. Bir sahifa qo‘lda vizual ko‘rildi.
Jami160 generator,717 render sahifa;33 hujjatning162 sahifasi qo‘lda ko‘rilgan.
Telegram jonli sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/applications-for-legal bo‘limidan
9 namuna olindi. Manba 1133 reklama va1115 lizing shartnomalarini shu bo‘limga
joylashtirgan; katalog nomlari saqlanadi. 1115 formasidagi33,260 formasidagi
3,4,5,6,8,9,10,13 maydonlar previewda yo‘q va so‘ralmaydi. 260 previewdagi
31,32 markerlar o‘z tavsifi bilan so‘raladi. Manbadagi takrorlar saqlangan;
260 preview boshida tashkilot va rahbar nomlari bir necha marta takrorlanadi.
9 generator va tasdiqlash oqimi tekshirildi, barcha20 sahifa qo‘lda ko‘rildi.
1115 rekvizit va imzolar bo‘linishi tuzatildi. Jami169 generator,737 sahifa;
42 hujjatning182 sahifasi qo‘lda ko‘rilgan. Telegram jonli sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/applications-for-individuals
bo‘limining5 namunasi preview va forma bilan olindi. Barcha forma maydonlari
previewda mavjud; maxsus radio yo‘q. 297 hujjatlar rekvizitlari/soni jadvali va
296 qarindoshlar jadvali manbada to‘ldirish maydoniga ulanmagan va saqlangan;
Wordda qo‘lda to‘ldiriladi. 5 generatorning savol-javobi, tasdiqlash va matn
ketma-ketligi tekshirildi; barcha5 sahifa qo‘lda ko‘rildi. Jami174 generator,
742 sahifa;47 hujjatning187 sahifasi qo‘lda ko‘rilgan. Jonli Telegram sinovi yo‘q.

2026-10-14: https://yurxizmat.uz/uz/category/for-kids joriy katalogining
barcha sahifalaridan47 namuna olindi. Qidiruv tizimining eski sahifa nusxasi
bilan joriy HTML ro‘yxati farq qiladi; bot joriy HTML tartibidan foydalanadi.
2094 formasidagi26,1578 formasidagi10,1509 formasidagi8 maydonlar previewda
yo‘q va so‘ralmaydi. Preview matni, raqamlashi, qonun havolalari va bo‘sh
kataklar saqlangan; bu amaldagi qonunchilikka muvofiqlik auditi emas.
Barcha47 generatorning maydonlari, tasdiqlash oqimi va manba matni tartibi
tekshirildi. 57 sahifa avtomatik;2107,2006,1583,1511,1442,1358 namunalarining
9 sahifasi qo‘lda ko‘rildi. Jami221 generator,799 render sahifa;53 hujjatning
196 sahifasi qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/petitions bo‘limidagi5 namuna
preview va forma bilan olindi. 2587 va2546 formasidagi4 sana maydoni previewda
yo‘q va so‘ralmaydi. 2587 shrift11.5pt qilinib, imzo alohida sahifaga chiqishi
bartaraf etildi. Qolgan manba matni va raqamlashi saqlanadi; yuridik audit emas.
5 generator, tasdiqlash va manba matni ketma-ketligi tekshirildi; barcha5 sahifa
qo‘lda ko‘rildi. Jami226 generator,804 render sahifa;58 hujjatning201 sahifasi
qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/personal-applications bo‘limidagi
6 namuna preview va forma bilan olindi. Barcha maydonlar previewda mavjud,
maxsus radio yo‘q. 2167,1895 previewlari buyruqlar,1937 ariza; katalog nomlari
saqlangan. 129 previewdagi tashkilot nomi va ayrim rekvizit takrorlari manbada
ham bor va saqlangan. Qonun havolalarining dolzarbligi audit qilinmagan.
6 generatorning barcha maydonlari,tasdiqlash oqimi va matn tartibi tekshirildi.
Barcha7 sahifa qo‘lda ko‘rildi. Jami232 generator,811 render sahifa;64 hujjatning
208 sahifasi qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/notifications bo‘limidagi2 namuna
preview va forma bilan olindi. 148 formasidagi4,6 maydonlar previewda yo‘q;
so‘ralmaydi. Manba matni va qonun havolalari saqlangan; yuridik dolzarblik
auditi bajarilmagan. Ikkala generator, maydonlar va tasdiqlash oqimi tekshirildi;
barcha2 sahifa qo‘lda ko‘rildi. Jami234 generator,813 render sahifa;66 hujjatning
210 sahifasi qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/commands joriy katalogining
barcha sahifalaridan136 namuna olindi. Qidiruv tizimidagi nusxadan farq bo‘lsa,
joriy HTML tartibi ishlatiladi. Formadagi previewga ulanmagan maydonlar
so‘ralmaydi; formasiz markerlar previewdagi tavsifi bilan so‘raladi. Ular har bir
namuna uchun `commands_audit.json`da qayd etilgan. Maxsus tanlovlar aniqlanmadi.
136 generatorning barcha maydonlari,tasdiqlash oqimi va manba matni tartibi
tekshirildi. 147 sahifa avtomatik;2692,2656,2575,2569,2486,2476,2415,198
namunalarining8 sahifasi qo‘lda ko‘rildi. Manba qonun havolalari saqlangan;
yuridik dolzarblik audit qilinmagan. Jami370 generator,960 render sahifa;
74 hujjatning218 sahifasi qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/acts bo‘limidagi12 namuna
preview va forma bilan olindi. 1910 formasidagi12,13,20;1852 formasidagi13,14
maydonlar previewda yo‘q va so‘ralmaydi. 1936 katalog nomida tushuntirishnoma
deyilgan, preview esa tushuntirish berishdan bosh tortish dalolatnomasi;
fayl shu preview turiga mos nomlanadi. 2560 preview oxirida savol/revizitlar
ro‘yxati ham bor va manba matni sifatida saqlangan. Bo‘sh mol-mulk jadvallari
Wordda qo‘lda to‘ldiriladi. 12 generator maydonlari,tasdiqlash oqimi va matn
tartibi tekshirildi; barcha14 sahifa qo‘lda ko‘rildi. Jami382 generator,974
render sahifa;86 hujjatning232 sahifasi qo‘lda ko‘rilgan. Yuridik dolzarblik
auditi va jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/personal-agreements bo‘limidagi
8 namuna preview va forma bilan olindi. 40 formasidagi16 maydon previewda
yo‘q va so‘ralmaydi;218 va40 namunalardagi formasiz markerlar previewdagi
tavsifi bilan so‘raladi. Manba takrorlari va qonun havolalari saqlangan;
yuridik dolzarblik auditi emas. Barcha8 generatorning maydonlari,tasdiqlash
va matn tartibi tekshirildi; barcha13 sahifa qo‘lda ko‘rildi. Jami390 generator,
987 render sahifa;94 hujjatning245 sahifasi qo‘lda ko‘rilgan.

2026-10-14: https://yurxizmat.uz/uz/category/other-documents bo‘limidagi
11 namuna preview va forma bilan olindi. 201 formasidagi30 maydon previewda
yo‘q va so‘ralmaydi;24,25 formasiz markerlar preview tavsifi bilan so‘raladi.
191 keng ta’til jadvali generatorning albom rejimida beriladi. Faqat manbadagi
bitta qator maydonlari botdan to‘ldiriladi; qo‘shimcha xodim/qatorlar Wordda
qo‘lda qo‘shiladi. Yig‘ma jild jadvali ham shu cheklovda saqlangan.
11 generator maydonlari,tasdiqlash va matn tartibi tekshirildi; barcha18 sahifa
qo‘lda ko‘rildi. Jami401 generator,1005 render sahifa;105 hujjatning263 sahifasi
qo‘lda ko‘rilgan. Yuridik dolzarblik auditi va jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/notarial-inheritance bo‘limining
7 namunasi preview va forma bilan olindi. 299:4,25;294 va292:27;238:31,32
forma maydonlari previewda yo‘q va so‘ralmaydi. Formasiz markerlar preview
tavsifi bilan so‘raladi; to‘liq qaydlar `notarial_inheritance_audit.json`da.
Notarial yozuvlar manbada qanday bo‘lsa shunday saqlangan; ular haqiqiy
tasdiqni bildirmaydi. Manba matnining yuridik dolzarbligi audit qilinmagan.
7 generator maydonlari,tasdiqlash va matn tartibi tekshirildi; barcha9 sahifa
qo‘lda ko‘rildi. Jami408 generator,1014 render sahifa;112 hujjatning272 sahifasi
qo‘lda ko‘rilgan. Jonli Telegram sinovi bajarilmagan.

2026-10-14: https://yurxizmat.uz/uz/category/notarial-registration katalogidan
242,241 namunalar preview va forma bilan olindi. 242:31,33,37,38 maydonlar
previewda yo‘q va so‘ralmaydi. Formasiz markerlar preview tavsifi bilan so‘raladi.
Previewdagi takroriy markerlar va242 matnidagi alohida c harfi manba holatida
saqlangan; yangi mazmun taxmin bilan yozilmagan. Ikkala generatorning maydonlari,
tasdiqlash va matn tartibi tekshirildi; barcha2 sahifa qo‘lda ko‘rildi. Jami410
generator,1016 render sahifa;114 hujjatning274 sahifasi qo‘lda ko‘rilgan.
Yuridik dolzarblik auditi va jonli Telegram sinovi bajarilmagan.

2026-10-14 yakuniy sikl: qolgan 41 katalog, 259 noyob yangi hujjat, 258 yuklangan va offline Word generatoriga ulangan. 2538 va oldingi 150 qayta so‘rovda HTTP 500. court.0.4, court.1.1, court.1.5, court.3 manba sahifalari bo‘sh. 13 radio hujjat moslashtirildi, 9 notarial hujjat shoxlari alohida saqlanadi. 267 davlat idorasi raqami davlat shoxiga bog‘langan. 259: 12-savol ulanmagan; 17 varianti matnda yo‘q, davlat tanlovida xususiy 18 iborasi chiqarilmaydi. 2084 manba sarlavhasida shaklga ulanmagan notarius F.I.O. va idora raqami uchun bo‘sh joylar Wordda qo‘lda to‘ldiriladi. 189 ikkinchi avtomobil maydonlari mustaqil. Jami 668 generator,1421 render sahifa;132 hujjatning296 sahifasi qo‘lda ko‘rildi. Manba yuridik dolzarbligi va jonli Telegram tekshirilmagan.
