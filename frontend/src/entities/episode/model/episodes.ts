export interface MasterVideoEpisode {
  lessonNumber: number;
  title: string;
  shortTitle: string;
  category: 'Strategiya' | 'Taqqoslash' | 'Soliq Rejimi' | 'Qonuniylik' | 'Xatolar' | 'Raqamli Nazorat' | 'Hujjatlar' | 'ROI & Autsorsing' | 'Moliya & Kassa' | 'Yo\'l Xaritasi';
  estimatedDuration: string;
  thumbnailText: string;
  thumbnailVisualIdea: string;
  hook0to15s: string;
  entrepreneurPainPoint: string;
  keyTakeaway: string;
  sections: {
    timestamp: string;
    headline: string;
    scriptOutline: string;
    bRollVisuals: string;
  }[];
  addressedComments: {
    question: string;
    expertAnswer: string;
  }[];
  leadMagnet: {
    name: string;
    description: string;
    callToAction: string;
  };
  funnelRole: string; // Universe Group darsiga qiyosiy vazifasi
}

export const MASTER_VIDEO_SERIES: MasterVideoEpisode[] = [
  {
    lessonNumber: 1,
    title: "Biznes Buxgalteriyasi: Noldan Boshlayotgan Tadbirkorning Eng Katta Xatosi (2026)",
    shortTitle: "1-Dars: Buxgalteriya Poydevori & Founder Kirish",
    category: "Strategiya",
    estimatedDuration: "14:20",
    thumbnailText: "BIZNESINGIZNI YUQ QILADIGAN 1 TA XATO!",
    thumbnailVisualIdea: "FinCo eksperti/asoschisi jiddiy qarashda, orqa fonda yonayotgan hisobot qog'ozlari va 100 mln so'mlik qizil jarima talabnomasi.",
    hook0to15s: "«O'zbekistonda ochilgan har 10 ta biznesdan 8 tasi dastlabki ikki yilda bankrot bo'ladi. Va bilasizmi, eng dahshatlisi nima? Ularning 60 foizi yomon mahsulot yoki sotuv yo'qligidan emas, aynan buxgalteriya va soliqdagi bitta beparvolik sabab yopiladi. Bugun men sizga tadbirkor sifatida biznesingizni birinchi kundan qanday himoya qilishni ko'rsataman.»",
    entrepreneurPainPoint: "Tadbirkor faqat sotuv va mahsulot haqida o'ylaydi, buxgalteriyani 'keyinroq qilsa ham bo'ladigan ikkinchi darajali qog'ozbozlik' deb hisoblaydi.",
    keyTakeaway: "Buxgalteriya — bu soliq idorasiga hisobot berish emas, bu biznes egasining shaxsiy moliyaviy xavfsizlik qalqoni.",
    funnelRole: "Universe Group 1-Darsi (Intro | Asoschi) andozasi: Ishtiyoq uyg'otish, xatoni fosh qilish, FinCo ekspertlik maqomini o'rnatish.",
    sections: [
      {
        timestamp: "00:00 - 01:30",
        headline: "Kuchli Xuk va Tadbirkorlik statistikasi",
        scriptOutline: "Nima uchun O'zbekiston bozorida raqamlar bilan gaplashmaydigan tadbirkor uzoqqa bormaydi? Soliq islohotlari va avtomatlashgan nazorat tizimlari haqida ogohlantirish.",
        bRollVisuals: "O'zbekiston Soliq qo'mitasining yangi ma'lumotlar bazasi, kameral tekshiruv grafikalari, studiyada dinamik kadrlar."
      },
      {
        timestamp: "01:30 - 05:00",
        headline: "«Menda hali aylanma kichik, buxgalter shart emas» degan illyuziya",
        scriptOutline: "Yangi ochilgan do'kon yoki xizmat ko'rsatish korxonasi hisob raqamini shaxsiy karta deb adashtirishi. Birinchi qonunbuzarlik qanday boshlanadi?",
        bRollVisuals: "Animatsion sxema: Shaxsiy karta vs Korxona hisob raqami. Qizil taqiq belgisi."
      },
      {
        timestamp: "05:00 - 09:30",
        headline: "Buxgalteriyaning 3 ta asosiy ustuni: Kassa, Soliq va Boshqaruv",
        scriptOutline: "Buxgalteriya faqat soliq uchun emas, sof foydani aniq ko'rish uchun kerak. 100 mln tushum bo'lib, cho'ntakda nima uchun pul qolmasligi siri.",
        bRollVisuals: "FinCo Dashboard namunasi: Tushum, Xarajat, Sof Foyda, Soliq zaxirasi grafigi."
      },
      {
        timestamp: "09:30 - 13:00",
        headline: "10 darslik bepul kurs rejasini taqdim etish",
        scriptOutline: "Oldinda bizni nimalar kutyapti: YATT yoki MCHJ tanlash, 4% aylanma yoki QQS, 1 milliard chegarasi, Didox va E-imzo nazorati, qonuniy dividend yechish.",
        bRollVisuals: "10 ta darsning infografik yo'l xaritasi (Roadmap), animatsiyali chiptalar."
      },
      {
        timestamp: "13:00 - 14:20",
        headline: "CTA va Bepul Cheklist",
        scriptOutline: "Video ostidagi havola orqali «Tadbirkorning 2026-yilgi Buxgalteriya Poydevori» nomli bepul PDF qo'llanmani yuklab olish taklifi.",
        bRollVisuals: "Telegram bot va FinCo sayti QR kodi ekranda paydo bo'ladi."
      }
    ],
    addressedComments: [
      {
        question: "Hali korxonam endi ochildi, tushum yo'q bo'lsa ham hisobot topshirishim kerakmi?",
        expertAnswer: "Albatta! Hatto tushum '0' (nol) bo'lsa ham, nol hisobot muddatida topshirilmasa, soliq avtomat tarzda hisob raqamni muzlatadi (inkasso/blok) va jarima qo'llaydi."
      }
    ],
    leadMagnet: {
      name: "Tadbirkorning Buxgalteriya Poydevori Cheklisti (PDF)",
      description: "Biznesni ro'yxatdan o'tkazishdan boshlab birinchi 30 kunda bajarilishi shart bo'lgan 12 ta qonuniy vazifa.",
      callToAction: "Tavsifdagi havola orqali bepul yuklab oling va korxonangizni tekshiring!"
    }
  },
  {
    lessonNumber: 2,
    title: "O'zini O'zi Band Qilish, YaTT yoki MCHJ? Qaysi Biri Sizga Arzon va Xavfsiz?",
    shortTitle: "2-Dars: Huquqiy Shakl Tanlash (Taqqoslash)",
    category: "Taqqoslash",
    estimatedDuration: "16:45",
    thumbnailText: "YATT MI YOKI MCHJ? 100 MLN TEJANG!",
    thumbnailVisualIdea: "Tarozi tasviri: Bir pallasida YATT (yengil, lekin shaxsiy javobgarlik), ikkinchi pallasida MCHJ (jiddiy, cheklangan mas'uliyat).",
    hook0to15s: "«Agar siz noto'g'ri tashkiliy shakl tanlasangiz, yiliga 30-40 million so'm ortiqcha soliq to'laysiz yoki eng yomoni — shaxsiy uyingiz va mashinangiz bilan korxona qarzlari uchun javob berasiz. Bugun YATT, MCHJ va O'zini o'zi band qilishning hamma yashirin tomonlarini ochib beramiz.»",
    entrepreneurPainPoint: "Ko'pchilik do'stidan yoki tanish buxgalterdan so'rab shunchaki MCHJ yoki YATT ochadi, lekin ularning soliq stavkalari, hisobotlari va shaxsiy mulkiy xavflarini bilmaydi.",
    keyTakeaway: "YATT o'zining butun shaxsiy mulki bilan javob beradi; MCHJ faqat ustav fondi bilan. Xizmat ko'rsatuvchi kichik frilanserga o'zini o'zi band qilish kifoya.",
    funnelRole: "Universe Group 2-Darsi (Maktab vs IB/A-Level taqqoslash) andozasi: Asosiy tanlov oldidagi ikkilanishni bartaraf etish.",
    sections: [
      {
        timestamp: "00:00 - 02:00",
        headline: "Uchta shakl va asosiy xatolar",
        scriptOutline: "Odamlar qachon YATT ochishi kerak va qachon MCHJga o'tish zarur? Nima uchun ba'zilar darhol MCHJ ochib, qog'ozbozlikda bo'g'iladi?",
        bRollVisuals: "Taqqoslama infografik jadval: Soliqlar, Javobgarlik, Xodimlar olish imkoniyati."
      },
      {
        timestamp: "02:00 - 06:30",
        headline: "O'zini o'zi band qilish: Kimlarga ruxsat bor?",
        scriptOutline: "100 dan ortiq faoliyat turi, 0% daromad solig'i, yiliga bir marta BHM pensiya staji uchun. Qachon bu tizimdan foydalanish mumkin?",
        bRollVisuals: "O'zini o'zi band qilganlar ro'yxati (dasturchilar, dizaynerlar, repetitorlar, usta va hunarmandlar)."
      },
      {
        timestamp: "06:30 - 11:00",
        headline: "YATT (Yakka tartibdagi tadbirkor) — Afzalliklari va Yashirin Xavfi",
        scriptOutline: "Kassa apparati, naqd pul bilan ishlash qulayligi, lekin eng katta xavf: Shaxsiy mol-mulk (kvartira, mashina) bilan qarzga javobgarlik!",
        bRollVisuals: "Fuqarolik Kodeksi va Soliq Kodeksining javobgarlik moddalaridan ko'chirmalar."
      },
      {
        timestamp: "11:00 - 14:30",
        headline: "MCHJ (Mas'uliyati Cheklangan Jamiyat) — Qachon shart?",
        scriptOutline: "Sheriklar bilan biznes boshlash, investor jalb qilish, yirik korxonalarga xizmat sotish va xavflarni korxona hisobida cheklash.",
        bRollVisuals: "Hissadorlik ulushlari, dividend yechish mexanizmi animatsiyasi."
      },
      {
        timestamp: "14:30 - 16:45",
        headline: "Xulosa va FinCo Qaror Matritsasi",
        scriptOutline: "Sizning aylanmangiz va sohangizga qarab qaysi shaklni tanlash bo'yicha interaktiv tavsiyalar.",
        bRollVisuals: "FinCo Qaror Matritsasi (Decision Tree) ekranda bosqichma-bosqich chiziladi."
      }
    ],
    addressedComments: [
      {
        question: "YATT hisob raqamidagi pulni to'g'ridan-to'g'ri o'zimning plastik kartamga o'tkazsam bo'ladimi?",
        expertAnswer: "Ha, YATT soliqlarini (masalan, qat'iy yoki aylanma soliq) to'laganidan keyin qolgan sof mablag'ni shaxsiy ehtiyojlari uchun foizsiz va dividendsiz kartasiga o'tkazishi mumkin. MCHJda esa buni qilib bo'lmaydi — faqat dividend yoki maosh orqali!"
      }
    ],
    leadMagnet: {
      name: "«YATT vs MCHJ vs O'zini O'zi Band Qilish» Taqqoslash Matritsasi",
      description: "Barcha soliqlar, hisobotlar, jarimalar va afzalliklarni o'z ichiga olgan qiyosiy Excel/PDF jadval.",
      callToAction: "Qaysi shakl sizga mosligini 2 daqiqada aniqlash uchun jadvalni yuklab oling!"
    }
  },
  {
    lessonNumber: 3,
    title: "Aylanmadan Olinadigan Soliq (4%) vs QQS (12%) va Foyda Solig'i: Qaysi Biri Foydali?",
    shortTitle: "3-Dars: 4% Aylanma vs QQS 12% Taqqoslash",
    category: "Soliq Rejimi",
    estimatedDuration: "18:10",
    thumbnailText: "4% MI YOKI 12%? QAYSISI ARZON?",
    thumbnailVisualIdea: "Kalkulyator bilan o'ychan tadbirkor. Ekranda katta yashil '$35,000 tejash' yozuvi va formula.",
    hook0to15s: "«Ko'pchilik tadbirkorlar '4 foiz soliq 12 foizdan doim arzonroq' deb qattiq adashadi. Bugun men sizga nega ba'zi bizneslar 4% to'lab chala bankrot bo'layotgani va QQSga o'tgandan keyin soliqlari 2 barobar kamayganini real matematik hisob-kitoblar bilan isbotlab beraman!»",
    entrepreneurPainPoint: "Tadbirkorlar foiz raqamiga qarab adashadi (4 kichik, 12 katta deb o'ylashadi), lekin marja past bo'lgan savdo sohasida 4% aylanma solig'i butun sof foydani yeb qo'yishini tushunmaydi.",
    keyTakeaway: "Yuqori marjali (xizmatlar, konsalting) sohalarda 4% Aylanma solig'i zo'r. Ammo past marjali (ulgurji savdo, ishlab chiqarish, 5-10% ustama) sohalarda QQS va Foyda solig'i ancha tejamkor bo'lishi mumkin.",
    funnelRole: "Universe Group 3-Darsi (AQSh vs UK taqqoslash) andozasi: Chuqur tahlil orqali professional nufuzni maksimal ko'tarish.",
    sections: [
      {
        timestamp: "00:00 - 02:15",
        headline: "Mif: 4% doim 12% dan kichikmi?",
        scriptOutline: "Aylanmadan soliq tushumdan olinadi, xarajatlar chegirilmaydi. QQS esa faqat qo'shilgan qiymatdan olinadi va kiruvchi QQS hisobga olinadi.",
        bRollVisuals: "Jonli kalkulyator ekranda: Savdo marjasi 8% bo'lgan holatda soliqlarni hisoblash."
      },
      {
        timestamp: "02:15 - 07:00",
        headline: "1-Keys: Ulgurji savdo qiluvchi korxona misoli",
        scriptOutline: "Aylanma 900 mln so'm, tovar tannarxi 820 mln so'm. Foyda 80 mln. Aylanma soliq 36 mln (foydaning deyarli yarmi!). QQS tizimida esa kiruvchi fakturalar sabab soliq ancha kam chiqadi.",
        bRollVisuals: "Hisob-faktura namunalari, Didoxdagi QQS summasi satrlari."
      },
      {
        timestamp: "07:00 - 11:30",
        headline: "2-Keys: IT xizmatlari va dizayn agentligi",
        scriptOutline: "Aylanma 500 mln so'm, asosiy xarajat — oylik maosh (kiruvchi QQS yo'q). Bunday holatda 4% Aylanma solig'i mutlaq g'olib!",
        bRollVisuals: "Xizmat ko'rsatish sohasidagi daromad va soliq infografikasi."
      },
      {
        timestamp: "11:30 - 15:45",
        headline: "QQS tizimining qora tomonlari va xavflari",
        scriptOutline: "QQS bu murakkab buxgalteriya. Agar sizga ta'minotchi qalbaki yoki xato faktura bersa, soliq organi kiruvchi QQSni bekor qiladi va jarima yozadi.",
        bRollVisuals: "QQS to'xtatilishi (QQS ko'k va qizil xavf darajalari) reyting tizimi."
      },
      {
        timestamp: "15:45 - 18:10",
        headline: "FinCo Soliq Kalkulyatorini sinab ko'ring",
        scriptOutline: "O'z biznesingiz ko'rsatkichlarini kiritib, qaysi rejim arzonroq ekanini aniqlash taklifi.",
        bRollVisuals: "FinCo saytidagi interaktiv soliq simulyatori namoyishi."
      }
    ],
    addressedComments: [
      {
        question: "Agar men QQS to'lovchisi bo'lmasam, yirik korxonalar mendan mahsulot sotib oladimi?",
        expertAnswer: "Odatda yirik korxonalar (QQS to'lovchilari) QQS to'lamaydigan kichik firmalardan tovar olishni xohlamaydi, chunki ular kiruvchi QQSni hisobga ololmaydi. Demak, B2B yirik mijozlar bilan ishlash uchun QQSga ixtiyoriy o'tish strategik afzallik beradi."
      }
    ],
    leadMagnet: {
      name: "Soliq Rejimini Tanlash Bo'yicha Excel Kalkulyator",
      description: "Aylanma, xarajatlar va marjangizni kiritishingiz bilan 4% Aylanma solig'i va QQS+Foyda solig'ini avtomat solishtirib beruvchi formula fayli.",
      callToAction: "Videoning birinchi izohidagi havola orqali bepul yuklab oling!"
    }
  },
  {
    lessonNumber: 4,
    title: "1 Milliard So'm Aylanma: Nima Bo'ladi? QQSga Majburiy O'tishdagi 5 Ta Xavf",
    shortTitle: "4-Dars: 1 Milliard Chegarasi & QQSga O'tish",
    category: "Qonuniylik",
    estimatedDuration: "17:30",
    thumbnailText: "1 MILLIARDDAN OSHDINGIZMI? XAVF!",
    thumbnailVisualIdea: "1,000,000,000 UZS belgisini kesib o'tayotgan qizil lazer chizig'i, signallar va Soliq qo'mitasi binosi silueti.",
    hook0to15s: "«Agar sizning hisob raqamingizdagi yillik aylanma 999 milliondan 1 milliard 1 so'mga o'tsa — o'sha soniyadayoq qonun oldida siz boshqa odamsiz! Ko'pchilik tadbirkorlar buni bilmay, eskirgan 4 foiz to'lashda davom etadi va keyin yuz millionlab so'm qo'shimcha hisoblangan soliq hamda penya oladi. Bugun 1 milliard ostonasida nima qilish kerakligini bilib olasiz.»",
    entrepreneurPainPoint: "Aylanma 1 milliarddan oshganini tadbirkor kech sezadi yoki buxgalteri o'z vaqtida QQSga ariza bermaydi. Natijada soliq organi orqa sana bilan QQS hisoblab katta summa undiradi.",
    keyTakeaway: "1 milliard so'mga yetmasdan (masalan 850-900 mln bo'lgandayoq) QQSga tayyorgarlik ko'rish, ta'minotchilar bilan QQSli shartnomalarga o'tish va Didoxda QQS guvohnomasini faollashtirish shart.",
    funnelRole: "Universe Group 4-Darsi (Universitet tanlash) andozasi: O'sish nuqtasiga yetgan bizneslar uchun yo'l xaritasi.",
    sections: [
      {
        timestamp: "00:00 - 02:30",
        headline: "1 milliard chegarasi qanday ishlaydi?",
        scriptOutline: "Yillik kalendar yili emas, balki 12 oylik ketma-ketlik yoki soliq davri qanday tekshiriladi? Soliq axborot tizimi qanday avtomat fiksatsiya qiladi?",
        bRollVisuals: "Soliq bazasidagi avtomat hisoblagich, ogohlantirish xabarnomasi namunasi."
      },
      {
        timestamp: "02:30 - 06:45",
        headline: "1-Xato: Kech qolish va QQS guvohnomasisiz qolish",
        scriptOutline: "QQS guvohnomasini olish uchun soliq xavf darajasi (E-aktiv, ijara shartnomasi, xodimlar soni) to'g'ri bo'lishi shart. Aks holda rad javobi beriladi.",
        bRollVisuals: "my.soliq.uz kabinetidagi QQS ro'yxatga olish oynasi, ko'rsatkichlar."
      },
      {
        timestamp: "06:45 - 10:30",
        headline: "2-Xato: Narxlarni qayta hisoblamaslik",
        scriptOutline: "Mijozlaringizga sotayotgan tovaringizga 12% QQS qo'shiladimi yoki narx ichidan to'laysizmi? Marjangiz 12% ga qisqarib ketmasligi uchun narx siyosatini to'g'irlash.",
        bRollVisuals: "Narx shakllanishi jadvali: Tannarx + Ustama + 12% QQS = Yakuniy chakana narx."
      },
      {
        timestamp: "10:30 - 14:15",
        headline: "3-Xato: Birlamchi hujjatlarsiz xarajatlar",
        scriptOutline: "QQSga o'tgandan keyin siz Foyda solig'i (15%) to'lovchisiga ham aylanasiz. Agar xarajatingizni qonuniy faktura bilan isbotlay olmasangiz, 15% foyda solig'i butun aylanmangizga tushadi!",
        bRollVisuals: "Didox orqali kirgan va kirmagan xarajatlar taqqoslashi."
      },
      {
        timestamp: "14:15 - 17:30",
        headline: "FinCo Mutaxassisining Tavsiyasi",
        scriptOutline: "1 milliardga yetayotgan bo'lsangiz, FinCo mutaxassislari bilan bepul 30 daqiqalik audit o'tkazing va xavfsiz o'ting.",
        bRollVisuals: "FinCo kontaktlari va tekin konsultatsiya tugmasi."
      }
    ],
    addressedComments: [
      {
        question: "Agar aylanmam 1 milliarddan oshsa, lekin yana kamaysa, qaytib 4% aylanmaga o'tsam bo'ladimi?",
        expertAnswer: "Soliq Kodeksiga ko'ra, siz QQS to'lovchisi bo'lganingizdan keyin kamida 12 oy davomida ushbu tizimda qolishingiz kerak. Faqat keyingi yilda aylanmangiz 1 milliarddan past bo'lib qolsagina, aylanma solig'iga qaytish arizasini berish huquqi paydo bo'ladi."
      }
    ],
    leadMagnet: {
      name: "QQSga Xavfsiz O'tishning 15 Qadamlik Cheklisti",
      description: "QQS guvohnomasini olish, xodimlar, ijara, shartnomalar va Didox sozlamalarini 0 dan tekshirish qo'llanmasi.",
      callToAction: "QQSda jarimaga tushmaslik uchun cheklistni profilingizga saqlab oling!"
    }
  },
  {
    lessonNumber: 5,
    title: "Soliq Xatlari, Inkasso va Jarimalar: Tadbirkorlar Yo'l Qo'yadigan 7 Ta Eng Qimmat Xato",
    shortTitle: "5-Dars: Eng Qimmat 7 Xato & Jarimalar",
    category: "Xatolar",
    estimatedDuration: "20:05",
    thumbnailText: "7 TA ENG QIMMAT XATO! HISOBLAR BLOK!",
    thumbnailVisualIdea: "Muzlagan bank kartasi, 'INKASSO: 74,500,000 UZS' yozuvi va boshi changallangan tadbirkor.",
    hook0to15s: "«Ertalab uyg'onsangiz va hisob raqamingizdan barcha pullar soliq organi tomonidan yechib olinganini (inkasso) ko'rsangiz nima qilasiz? Bugun biz O'zbekistondagi yuzlab korxonalarni tahlil qilib, tadbirkorlarning 90 foizi yo'l qo'yadigan eng qimmat 7 ta xatoni ko'rsatamiz. Ularning bittasini to'g'irlash orqali ham siz millionlab so'mni saqlab qolasiz.»",
    entrepreneurPainPoint: "Tadbirkor soliq qonunlarini buzayotganini hatto bilmaydi: shaxsiy xarajatlarni korxonadan to'laydi, naqd pul bilan noqonuniy hisoblashadi, 'bir kunlik' firmalardan faktura oladi.",
    keyTakeaway: "Soliq tekshiruvi kelishini kutish kerak emas — soliq algoritmlari kameral tahlilda har bir shubhali o'tkazmani sun'iy intellekt orqali avtomat aniqlaydi.",
    funnelRole: "Universe Group 5-Darsi (Ota-onalarning eng katta xatosi) andozasi: Eng kuchli og'riq va xatolarni ochib berish orqali tomoshabinni hushyor tortirish.",
    sections: [
      {
        timestamp: "00:00 - 02:40",
        headline: "1-Xato: Korxona pulini shaxsiy cho'ntak deb bilish",
        scriptOutline: "Restoranda ovqatlanish, shaxsiy mashina ta'miri, oilaviy xaridlarni korxona korporativ kartasidan to'lash va hujjatlashtirmaslik oqibatlari.",
        bRollVisuals: "Korporativ karta orqali to'lovlar va ularning soliq tekshiruvidagi qizil bayroqlari (red flags)."
      },
      {
        timestamp: "02:40 - 05:30",
        headline: "2-Xato: 'Obnal' yoki bir kunlik firmalar bilan ishlash",
        scriptOutline: "Naqd pul kerak bo'lganda soxta shartnomalar tuzish. Soliq qo'mitasining 'shubhali korxonalar' bazasi va 100% QQS bekor bo'lishi xavfi.",
        bRollVisuals: "Soliq qo'mitasining xavf tahlili sxemasi va 'Risk-tahlil' tizimi."
      },
      {
        timestamp: "05:30 - 08:45",
        headline: "3-Xato: Kassa chekini urmaslik yoki kechiktirish",
        scriptOutline: "Soliq hamkor ilovasi orqali xaridorlarning 1% keshbek talabi va shikoyat tushishi. 1-marta 5 mln, 2-marta 10 mln, 3-marta 20 mln so'mlik jarimalar.",
        bRollVisuals: "Onlayn-NKM apparati, chek urish jarayoni va Soliq hamkor ilovasi ekrani."
      },
      {
        timestamp: "08:45 - 12:00",
        headline: "4-Xato: Buxgalterning 'hammasi joyida' degan so'ziga ko'r-ko'rona ishonish",
        scriptOutline: "Hisobotlar oylar davomida topshirilmagani faqat hisob raqamga inkasso tushgandagina fosh bo'lishi.",
        bRollVisuals: "Didox va my.soliq.uz kabinetidagi qizil rangli 'Muddati o'tgan' hisobotlar."
      },
      {
        timestamp: "12:00 - 15:30",
        headline: "5, 6, 7-Xatolar: Mehnat daftarchasi, E-aktiv va Ijara shartnomasi",
        scriptOutline: "Ijara shartnomasini E-ijarada ro'yxatdan o'tkazmaslik, xodimlarni Mehnat.uz da rasmiylashtirmay konvertda oylik berish.",
        bRollVisuals: "Ijara portalidagi qadamlar va soliq xavfining oshishi."
      },
      {
        timestamp: "15:30 - 20:05",
        headline: "Yechim: Qanday qilib xavflarni 0 ga tushirish mumkin?",
        scriptOutline: "FinCo tomonidan taqdim etiladigan ichki nazorat tizimi va huquqiy xavfsizlik kafolati.",
        bRollVisuals: "FinCo xavfsizlik auditining natijalar ekrani."
      }
    ],
    addressedComments: [
      {
        question: "Agar shaxsiy kartamga ko'p pul tushsa, soliq buni tekshiradimi?",
        expertAnswer: "Ha! Markaziy bank va Soliq qo'mitasining o'zaro integratsiyasi bor. Agar jismoniy shaxs kartasiga doimiy ravishda notanish shaxslardan yirik summalarda tushumlar bo'lsa, bu noqonuniy tadbirkorlik sifatida baholanib, tushuntirish xati talab qilinishi mumkin."
      }
    ],
    leadMagnet: {
      name: "Tadbirkorlar Uchun 7 Ta Qimmat Xato Audit Cheklisti",
      description: "Korxonangizda qaysi xatolar mavjudligini mustaqil aniqlash uchun test-so'rovnoma.",
      callToAction: "O'z biznesingizni bugunoq tekshirib olish uchun havoladan yuklab oling!"
    }
  },
  {
    lessonNumber: 6,
    title: "Didox, E-Imzo va Soliq Kabineti: Tadbirkor O'zi Nazorat Qilishi Kerak Bo'lgan 5 Ta Tugma",
    shortTitle: "6-Dars: Didox & Raqamli Asboblar Nazorati",
    category: "Raqamli Nazorat",
    estimatedDuration: "15:50",
    thumbnailText: "DIDOX VA E-IMZO: O'ZINGIZ TEKSHIRING!",
    thumbnailVisualIdea: "Kompyuter ekranida Didox va my.soliq.uz ochiq, qo'lida fleshka (E-imzo) ushlagan rahbar. Ko'rsatgichlar bilan 5 ta muhim joy belgilangan.",
    hook0to15s: "«Buxgalteringiz sizga 'hamma hisobotlarni topshirdim, xotirjam bo'ling' deb aytdimi? Unga ishonish yaxshi, lekin tekshirish undan ham yaxshiroq! Bugun men sizga Didox va Soliq kabinetiga kirib, bor-yo'g'i 3 daqiqada buxgalteringiz to'g'ri ishlayotganini qanday tekshirishni ko'rsataman.»",
    entrepreneurPainPoint: "Tadbirkorlar o'z elektron imzosini buxgalterga berib qo'yadi va hech qachon shaxsiy kabinetiga kirmaydi. Natijada xato fakturalar tasdiqlanib ketadi yoki o'z vaqtida e'tiroz bildirilmaydi.",
    keyTakeaway: "E-imzo kaliti — bu sizning qonuniy qo'l qo'yishingiz demakdir. Didoxdagi 5 ta tekshiruv punkti orqali har haftada 5 daqiqa ichida biznesingizni nazorat qiling.",
    funnelRole: "Universe Group 6-Darsi (Common App / UCAS tizimlari) andozasi: Amaliy dasturlar va platformalarda ishlash ko'nikmasi.",
    sections: [
      {
        timestamp: "00:00 - 02:10",
        headline: "E-imzo xavfsizligi va rahbar javobgarligi",
        scriptOutline: "Elektron raqamli imzo (ERI) bilan qo'yilgan imzo sud va soliqda 100% haqiqiy deb tan olinadi. Nima uchun uni nazoratsiz qoldirib bo'lmaydi?",
        bRollVisuals: "E-imzo USB fleshkasi va xavfsiz saqlash qoidalari."
      },
      {
        timestamp: "02:10 - 05:40",
        headline: "1-Tugma: Didoxda kutilayotgan (kiruvchi) hisobvaraq-fakturalar",
        scriptOutline: "Siz sotib olmagan tovarlar uchun faktura kelgan bo'lsa, qanday rad etish (otklonit) kerak? 10 kunlik muddat va uning oqibati.",
        bRollVisuals: "Didox interfeysi: Kiruvchi hujjatlar ro'yxati, Rad etish sababini yozish oynasi."
      },
      {
        timestamp: "05:40 - 09:00",
        headline: "2-Tugma: E-ijara va E-aktiv holati",
        scriptOutline: "Korxonangizning omborida tovar qoldig'i to'g'rimi? E-aktivda tovar yo'q bo'lsa, uni boshqa firmaga sotib bo'lmaydi.",
        bRollVisuals: "E-aktiv moduli: Tovar kirimi va chiqimi harakati."
      },
      {
        timestamp: "09:00 - 12:20",
        headline: "3 va 4-Tugmalar: Soliqdagi 'Shaxsiy hisob kartochkasi' (Saldo)",
        scriptOutline: "Soliqdan qarzingiz bormi yoki ortiqcha to'lov (pereplata)? Buni 30 soniyada bilish yo'li.",
        bRollVisuals: "my.soliq.uz kabinetidagi Kartochka raschyotov: Debet, Kredit, Saldo ko'rinishi."
      },
      {
        timestamp: "12:20 - 15:50",
        headline: "5-Tugma: Talabnomalar va Xabarnomalar bo'limi",
        scriptOutline: "Soliq idorasi yuborgan har bir xatga 10 kun ichida javob berilishi shart. Buxgalter ko'rmay qolmasligi uchun rahbarga Telegram bildirishnoma ulash.",
        bRollVisuals: "Soliq qo'mitasi Telegram botiga ulanish va avtomat xabarlar olish."
      }
    ],
    addressedComments: [
      {
        question: "Agar Didox orqali xato fakturani tasdiqlab qo'ygan bo'lsam, uni bekor qilsa bo'ladimi?",
        expertAnswer: "Ha, lekin bu faqat ikki tomonlama 'Tuzatuvchi faktura' (Ispravitelniy) yoki 'Qo'shimcha faktura' yuborish va har ikki tomon imzolashi orqali amalga oshiriladi. Shuning uchun tasdiqlashdan oldin rahbar yoki mas'ul shaxs tekshirishi juda muhim."
      }
    ],
    leadMagnet: {
      name: "Rahbar Uchun Didox va My.soliq.uz Ekran Qo'llanmasi (Skrinshotlar bilan)",
      description: "Qaysi menyuga kirish va nimalarni tekshirish kerakligini ko'rsatuvchi 1 varaqli vizual infografika.",
      callToAction: "Ushbu qo'llanmani ish stolingizga saqlab qo'ying!"
    }
  },
  {
    lessonNumber: 7,
    title: "Birlamchi Hujjatlar va Kameral Tekshiruv: Soliq Tekshiruvchisi Kelganda Sizni Qutqaruvchi Qog'ozlar",
    shortTitle: "7-Dars: Birlamchi Hujjatlar & Kameral Himoya",
    category: "Hujjatlar",
    estimatedDuration: "17:15",
    thumbnailText: "SOLIQDAN TALABNOMA KELDI! NIMA QILISH KERAK?",
    thumbnailVisualIdea: "G'alvir, papka to'la muhrli shartnomalar, qabul qilish-topshirish dalolatnomalari va 'TEKSHIRUVDAN O'TDI' yashil muhri.",
    hook0to15s: "«Soliq qo'mitasidan 'Kameral soliq tekshiruvi to'g'risida talabnoma' keldimi? Vahimaga tushmang! Ammo e'tiborsiz ham qoldirmang. 10 ish kunida to'g'ri hujjatlar bilan javob bermasangiz, avtomat hisobingiz bloklanadi va soliq hisoblanadi. Bugun soliq talabnomasiga yuridik to'g'ri javob berish sirlarini ochamiz.»",
    entrepreneurPainPoint: "Tadbirkor shartnoma, ishonchnoma (doverennost) yoki akt tuzmasdan faqat pul o'tkazish bilan cheklanadi. Tekshiruvda esa barcha xarajatlar asossiz deb topilib, soliqqa tortiladi.",
    keyTakeaway: "Har bir so'm xarajat orqasida 3 ta muqaddas hujjat turishi shart: Shartnoma, Hisobvaraq-faktura va Bajarilgan ishlar dalolatnomasi (Akt/TTN).",
    funnelRole: "Universe Group 7-Darsi (IELTS, SAT, CV hujjatlar paketi) andozasi: Talab qilinadigan hujjatlar tizimini tartibga solish.",
    sections: [
      {
        timestamp: "00:00 - 02:20",
        headline: "Kameral tekshiruv nima va u qanday boshlanadi?",
        scriptOutline: "Soliq xodimi ofisingizga kelmaydi — kompyuter tahlili orqali nomuvofiqlik aniqlanadi va elektron talabnoma jo'natiladi.",
        bRollVisuals: "Kameral talabnoma rasmiy formasi, qizil shtamp va matni."
      },
      {
        timestamp: "02:20 - 06:15",
        headline: "3 ta ajralmas hujjat: Shartnoma, Faktura, Akt",
        scriptOutline: "Pul to'langan, lekin dalolatnoma (akt) imzolanmagan bo'lsa xizmat ko'rsatilgan hisoblanmaydi. Tovar transport yukxati (TTN) qachon kerak?",
        bRollVisuals: "Hujjatlar zanjiri animatsiyasi: 1. Shartnoma -> 2. To'lov -> 3. Yetkazib berish (TTN) -> 4. Faktura va Akt."
      },
      {
        timestamp: "06:15 - 10:45",
        headline: "Talabnomaga javob xati qanday yoziladi?",
        scriptOutline: "1-qoida: Muddatni o'tkazib yubormaslik (10 ish kuni). 2-qoida: Hisob-kitob jadvallari va ilovalar bilan asoslash. 3-qoida: Qonun moddalariga havola berish.",
        bRollVisuals: "FinCo yuristlari tayyorlagan Namunaviy Javob Xati hujjati."
      },
      {
        timestamp: "10:45 - 14:30",
        headline: "Hujjatlarni arxivlash: Qog'ozmi yoki elektron?",
        scriptOutline: "O'zbekistonda elektron hujjatlar qonuniy kuchga ega. Qog'ozbozlikdan butunlay qutulish va bulutli arxiv yaratish usullari.",
        bRollVisuals: "Bulutli papka tizimi, arxivlangan fayllar qidiruvi."
      },
      {
        timestamp: "14:30 - 17:15",
        headline: "FinCo Yuridik va Buxgalteriya himoyasi",
        scriptOutline: "Agar talabnoma olgan bo'lsangiz, uni FinCo mutaxassislariga yuboring — biz siz uchun professional javob xati tayyorlaymiz.",
        bRollVisuals: "FinCo himoya xizmati va mijozlar minnatdorchiliklari."
      }
    ],
    addressedComments: [
      {
        question: "Agar talabnomada ko'rsatilgan soliq summasi bilan rozi bo'lmasam, to'lamaslikka haqqim bormi?",
        expertAnswer: "Albatta! Talabnoma — bu yakuniy qaror emas, balki tushuntirish berish talabidir. Agar siz 10 kun ichida hujjatlar bilan o'z haqligingizni isbotlab asosli javob bersangiz, talabnoma bekor qilinadi. Faqat indamay o'tirsangizgina u avtomat qarorga aylanadi."
      }
    ],
    leadMagnet: {
      name: "Soliq Talabnomasiga Universal Yuridik Javob Xati Shablonlari",
      description: "Eng ko'p uchraydigan 5 ta soliq savoliga tayyor Word formatidagi javob xatlari.",
      callToAction: "Favqulodda vaziyatda qo'l ostingizda bo'lishi uchun yuklab oling!"
    }
  },
  {
    lessonNumber: 8,
    title: "Shtatdagi Buxgalter vs Buxgalteriya Autsorsing (FinCo): Korxona Qancha Pul Tejaydi?",
    shortTitle: "8-Dars: Shtat vs Autsorsing ROI & Tejamkorlik",
    category: "ROI & Autsorsing",
    estimatedDuration: "16:30",
    thumbnailText: "SHTATDAGI BUXGALTER YOKI AUTSORSING?",
    thumbnailVisualIdea: "Taqqoslash stendi: Chapda zerikkan buxgalter, kompyuter stoli, choynak va 12 mln so'mlik oylik xarajati; O'ngda professional FinCo komandasi va atigi 3 mln so'mlik autsorsing narxi.",
    hook0to15s: "«Sizning korxonangizda buxgalter qancha maosh oladi? 5 millionmi? 8 millionmi? Aslida siz unga ikki barobar ko'proq xarajat qilyapsiz: ish o'rni, 1C litsenziyasi, ijtimoiy soliq, kasallik ta'tili va eng yomoni — uning xatosi uchun to'lanadigan jarimalar! Keling, buni aniq raqamlarda hisoblaymiz.»",
    entrepreneurPainPoint: "Tadbirkor 'buxgalter ko'z oldimda o'tirishi kerak' degan eski stereotip bilan yashaydi, lekin shtatdagi buxgalter ketib qolsa yoki xato qilsa, moliyaviy javobgarlikni bo'yniga olmasligini bilmaydi.",
    keyTakeaway: "Autsorsing — bu faqat xarajatni 50-70% tejash emas, eng asosiysi: Shartnoma bo'yicha moddiy javobgarlik va FinCo sug'urtasi bilan himoyalanish.",
    funnelRole: "Universe Group 8-Darsi (O'qish o'zini oqlaydimi? ROI hisobi) andozasi: Moliyaviy foyda va sarmoya samarasini isbotlash.",
    sections: [
      {
        timestamp: "00:00 - 02:15",
        headline: "Shtatdagi xodimning yashirin xarajatlari",
        scriptOutline: "6 mln so'm oylik = 720 ming ijtimoiy soliq + kompyuter va mebel amortizatsiyasi + 1C bazasi va ERI fleshkalari xarajati.",
        bRollVisuals: "Haqiqiy xarajatlar piramidasi: Ko'rinadigan maosh vs Yashirin xarajatlar."
      },
      {
        timestamp: "02:15 - 06:30",
        headline: "Eng katta xavf: Bitta odamga qaramlik (Human factor)",
        scriptOutline: "Buxgalter to'satdan kasal bo'lib qoldi, tug'ruq ta'tiliga ketdi yoki janjallashib ketib qoldi. Yangi buxgalter kelguncha hisobotlar kechikadi, eski bazada esa tartibsizlik.",
        bRollVisuals: "Ofisdagi sarosima, yangi buxgalterning 'buni kim qilgan o'zi?' degan holati."
      },
      {
        timestamp: "06:30 - 10:45",
        headline: "Buxgalteriya autsorsingi qanday ishlaydi?",
        scriptOutline: "Siz bitta odamni emas, butun jamoani yollaysiz: birlamchi hisobchi, bosh hisobchi, soliq maslahatchisi va yurist. Hammasi uzluksiz, ta'tilsiz va kasalsiz ishlaydi.",
        bRollVisuals: "FinCo jamoasining ish jarayoni, ko'p bosqichli nazorat tizimi."
      },
      {
        timestamp: "10:45 - 14:00",
        headline: "Yuridik javobgarlik va Shartnoma kafolati",
        scriptOutline: "Oddiy buxgalter ishdan ketsa jarimani qoplay olmaydi. FinCo esa shartnoma asosida o'z xatosi uchun to'liq moddiy javobgarlikni o'z zimmasiga oladi.",
        bRollVisuals: "FinCo xizmat ko'rsatish shartnomasidagi moddiy kafolat bandi."
      },
      {
        timestamp: "14:00 - 16:30",
        headline: "Xulosa va Xarajat Kalkulyatori",
        scriptOutline: "O'z biznesingiz uchun oylik tejovni hisoblang va FinCo bilan hamkorlik shartlarini bilib oling.",
        bRollVisuals: "FinCo tarif rejalari taqqoslash ekrani."
      }
    ],
    addressedComments: [
      {
        question: "Autsorsing kompaniyasi mening tijorat sirlarimni yoki daromadimni boshqalarga aytib qo'ymaydimi?",
        expertAnswer: "FinCo har bir mijoz bilan qat'iy NDA (Konfidensiallik to'g'risida shartnoma) imzolaydi. Ma'lumotlar shifrlangan bulutli serverlarda saqlanadi va ularga faqat ruxsat berilgan mutaxassislar kira oladi. Bitta shtatdagi xodimga qaraganda autsorsingda ma'lumot sizishi ehtimoli 10 barobar pastroq."
      }
    ],
    leadMagnet: {
      name: "Shtat vs Autsorsing Xarajat Taqqoslash Kalkulyatori",
      description: "Korxonangiz xodimlar soni va operatsiyalariga qarab oylik tejovni hisoblovchi kalkulyator.",
      callToAction: "Biznesingiz qancha tejashi mumkinligini bilish uchun yuklab oling!"
    }
  },
  {
    lessonNumber: 9,
    title: "Pulni Hisob Raqamdan Qonuniy Yechish: 5% Dividend, Xizmat Ko'rsatish Yoki Oylik? Xavfsiz Keshflow",
    shortTitle: "9-Dars: Pulni Qonuniy Yechish & Dividendlar",
    category: "Moliya & Kassa",
    estimatedDuration: "18:40",
    thumbnailText: "HISOBDAN PULNI QANDAY YECHISH KERAK?",
    thumbnailVisualIdea: "Katta qulf ochilayotgani, ichidan dollar va so'mlar chiqayotgani, yonida '5% DIVIDEND' yashil muhri.",
    hook0to15s: "«Hisob raqamingizda 500 million so'm turibdi, lekin siz uni shunchaki shaxsiy kartangizga o'tkaza olmaysiz! Agar o'tkazsangiz — soliq buni 'jismoniy shaxsning daromadi' deb topib, 12% daromad solig'i va jarima yozadi. Xo'sh, tadbirkor o'zining halol topgan pulini qanday qilib qonuniy va eng kam soliq bilan naqd qilishi mumkin?»",
    entrepreneurPainPoint: "Biznes egalarining eng katta azobi: 'Pul bor, lekin uni yechib olishda 20-30% soliqqa ketib qoladi yoki blokirovka xavfi bor'. Natijada yashirin sxemalarga murojaat qilishadi.",
    keyTakeaway: "Eng arzon va to'liq qonuniy yo'l — barcha soliqlardan keyingi sof foydani 5% stavkadagi Dividend shaklida taqsimlashdir.",
    funnelRole: "Universe Group 9-Darsi (Grantlar va moliyalashtirish) andozasi: Tomoshabinning shaxsiy cho'ntagi va manfaatiga to'g'ridan-to'g'ri bog'lash.",
    sections: [
      {
        timestamp: "00:00 - 02:40",
        headline: "Nega MCHJdagi pul sizning shaxsiy pulingiz emas?",
        scriptOutline: "Yuridik shaxs mol-mulki va ta'sischining shaxsiy mulki qonun bo'yicha ajratilgan. Korporativ kartadan pul yechish qoidalari.",
        bRollVisuals: "Yuridik shaxs g'aznasi vs Ta'sischi hamyoni tushuntirish animatsiyasi."
      },
      {
        timestamp: "02:40 - 06:50",
        headline: "1-Yo'l: Dividendlar (5% soliq)",
        scriptOutline: "Kvartal yoki yil yakunida ta'sischilar qarori bilan dividend to'lash. Buxgalteriya balansi qanday bo'lishi kerak? Zarar bo'lgan holatda dividend to'lab bo'lmaydi.",
        bRollVisuals: "Ta'sischilar umumiy yig'ilishi bayonnomasi va dividend to'lovi shablonlari."
      },
      {
        timestamp: "06:50 - 10:30",
        headline: "2-Yo'l: Rasmiy oylik maosh va bonuslar",
        scriptOutline: "Rahbarga oylik yozishning afzalligi: bu summa Foyda solig'idan xarajat sifatida chegiriladi! Lekin 12% JShShDS va 12% ijtimoiy soliq qachon foydali?",
        bRollVisuals: "Oylik xarajati va Foyda solig'idagi tejov taqqoslama infografikasi."
      },
      {
        timestamp: "10:30 - 14:15",
        headline: "3-Yo'l: Ta'sischi qarzini qaytarish (Beshubha va 0% soliq)",
        scriptOutline: "Agar biznesni boshlaganda ta'sischi korxonaga moliyaviy yordam (qarz) kiritgan bo'lsa, korxona bu qarzni foizsiz va 0% soliq bilan qaytarishi mumkin!",
        bRollVisuals: "Qarz shartnomasi va bank to'lov topshiriqnomasi misoli."
      },
      {
        timestamp: "14:15 - 18:40",
        headline: "Xavfli usullar: Nimalarni aslo qilish kerak emas?",
        scriptOutline: "Soxta xizmat ko'rsatish aktlari, shubhali o'zini o'zi band qilganlarga ommaviy pul o'tkazishlar va soliqning 'sxemani fosh qilish' algoritmlari.",
        bRollVisuals: "Soliq qo'mitasi talabnomasi va sud amaliyoti misollari."
      }
    ],
    addressedComments: [
      {
        question: "Dividendlarni har oy yechsa bo'ladimi yoki faqat yil oxiridami?",
        expertAnswer: "O'zbekiston Respublikasi 'MCHJ to'g'risida'gi Qonuniga muvofiq, agar korxona ustavida ko'rsatilgan bo'lsa, dividendlarni har chorakda (har 3 oyda) oraliq hisobot asosida taqsimlash mumkin. Har oy yechish qonuniy jihatdan qiyin, chunki oylik moliyaviy balans rasman tasdiqlanmaydi."
      }
    ],
    leadMagnet: {
      name: "Dividend To'lash Bo'yicha Bosqichma-Bosqich Yo'riqnoma va Qaror Shablonlari",
      description: "Ta'sischi qarori, hisob-kitob varaqasi va bank to'loviga to'g'ri maqsad yozish shablonlari to'plami.",
      callToAction: "Mablag'laringizni xavfsiz yechib olish uchun qo'llanmani oling!"
    }
  },
  {
    lessonNumber: 10,
    title: "Biznesingizni Qonuniy va Xotirjam Yuritishning 2026-Yilgi Yo'l Xaritasi (Master Roadmap) + FinCo Taklifi",
    shortTitle: "10-Dars: Yakuniy Master Roadmap & FinCo Bepul Audit",
    category: "Yo'l Xaritasi",
    estimatedDuration: "21:10",
    thumbnailText: "2026 BIZNES XARITASI! TIZIMLI BUXGALTERIYA!",
    thumbnailVisualIdea: "Katta strategik yo'l xaritasi (Roadmap), barcha 10 ta darsning bir-biriga ulanishi, FinCo bosh ofisi va 'Xotirjam Tadbirkor' timsoli.",
    hook0to15s: "«Mana, 10 kun davomida biz siz bilan O'zbekistonda biznes buxgalteriyasi va soliqlarning barcha sirlarini bosib o'tdik. Bugun — yakuniy dars! Men sizga biznesingizni bir umrga soliq jarimalari, tekshiruvlar va noaniqliklardan xalos qiluvchi to'liq tizimli Yo'l Xaritasini beraman. Va eng muhimi — FinCo jamoasidan shaxsan siz uchun maxsus sovg'amiz bor!»",
    entrepreneurPainPoint: "Barcha ma'lumotlarni eshitgach, tadbirkor 'hamma narsa tushunarli, lekin o'zim buni qanday boshlayman, kimga murojaat qilaman?' degan savol oldida qoladi.",
    keyTakeaway: "Tadbirkor o'z vaqtini sotuv va rivojlanishga sarflashi kerak; buxgalteriya va soliq masalalarini esa kafolat beruvchi professional tizimga topshirish eng to'g'ri biznes qaroridir.",
    funnelRole: "Universe Group 10-Darsi (Yakuniy dars | To'liq yo'l xaritasi va asosiy savdo taklifi) andozasi: Butun kursni yakunlab, auditoriyani FinCo mijoziga aylantirish.",
    sections: [
      {
        timestamp: "00:00 - 03:00",
        headline: "10 darsning asosiy xulosalari va tizim integratsiyasi",
        scriptOutline: "Shakl tanlash -> Soliq rejimi -> Birlamchi hujjatlar -> Raqamli nazorat -> Qonuniy keshflow. Bu bo'laklar bitta mexanizm sifatida qanday ishlaydi?",
        bRollVisuals: "Dinamik infografika: Barcha oldingi 9 dars kadrlaridan qisqa retro montaj."
      },
      {
        timestamp: "03:00 - 08:30",
        headline: "2026-yilgi Biznes Buxgalteriyasi Yo'l Xaritasi (Master Roadmap)",
        scriptOutline: "1-oy: Tarixiy hujjatlar auditi va xatolarni to'g'rilash. 2-oy: Didox va E-aktiv tizimini 100% yo'lga qo'yish. 3-oy: Moliyaviy rejalashtirish va soliq optimizatsiyasi.",
        bRollVisuals: "FinCo Master Roadmap to'liq interaktiv grafikasi ekranda."
      },
      {
        timestamp: "08:30 - 13:45",
        headline: "«O'zim qilaymi yoki mutaxassisga beraymi?» — Yakuniy tanlov",
        scriptOutline: "Agar o'zingiz qilsangiz qancha vaqt ketadi? Xato qilish bahosi qancha? FinCo bilan ishlaganda tadbirkor qanday qilib oyiga kamida 40 soat vaqt va millionlab so'm tejaydi?",
        bRollVisuals: "Tadbirkorning vaqt balansi: Buxgalteriyaga sarflangan asab vs Oilaga va biznes kengayishiga ajratilgan vaqt."
      },
      {
        timestamp: "13:45 - 18:30",
        headline: "FinCo Bepul Ekspert Auditi — Eksklyuziv Taklif",
        scriptOutline: "Videoni oxirigacha ko'rgan tomoshabinlar uchun FinCo mutaxassislaridan korxonangizning o'tgan 1 yillik hisobotlari va soliq holatini bepul tekshirib berish aksiyasi!",
        bRollVisuals: "FinCo audit hujjati namunasi, mijozlarning video fikrlari va natijalari."
      },
      {
        timestamp: "18:30 - 21:10",
        headline: "Yakuniy xulosa va aloqa",
        scriptOutline: "Kanalga obuna bo'lish, izohlarda o'z biznes sohangizni yozib qoldirish va tavsifdagi havola orqali FinCo bilan bog'lanish.",
        bRollVisuals: "FinCo YouTube outrosi, ekran kartochkalari va havola tugmalari."
      }
    ],
    addressedComments: [
      {
        question: "FinCo Buxgalteriya xizmatlarining narxi qancha va qanday boshlasak bo'ladi?",
        expertAnswer: "Narx korxonangizning aylanmasi, operatsiyalar soni va xodimlariga qarab individual belgilanadi (odatda shtatdagi bitta buxgalter maoshining yarmidan kamroq). Birinchi qadam — bepul diagnostika va audit. Buning uchun pastdagi havola orqali so'rov qoldirsangiz, mutaxassisimiz siz bilan 15 daqiqada bog'lanadi."
      }
    ],
    leadMagnet: {
      name: "2026-Yilgi Tadbirkorning To'liq Buxgalteriya Yo'l Xaritasi (Master PDF)",
      description: "Barcha 10 ta videodagi jadvallar, qonun moddalari, cheklistlar va shablonlarni birlashtirgan 35 sahifalik ensiklopediya.",
      callToAction: "Barcha materiallarni bir faylda bepul yuklab oling!"
    }
  }
];

export const YOUTUBE_GROWTH_TACTICS = [
  {
    tactic: "Shorts & Reels Traffic Funnel",
    description: "Har bir 15-20 daqiqalik darsdan 3 tadan eng shok va qiziqarli joylarini (xuklarni) 50 soniyalik Shorts qilib kesib, uzun darsga 'Related Video' havolasi bilan ulash.",
    expectedImpact: "Organik qamrovni 300-500% ga oshiradi va yangi tadbirkorlarni kanalga jalb qiladi."
  },
  {
    tactic: "Kommentlarda Ekspert Pin va Munozara",
    description: "Har bir video izohiga tadbirkorlarni fikrlashga undovchi savol qo'yish (masalan: 'Sizda buxgalter shtatdami yoki autsorsing? Oyiga qancha xarajat qilasiz?') va FinCo telegram-bot havolasini pin qilish.",
    expectedImpact: "Izohlar soni ko'payib YouTube algoritmlari videoni tavsiya etilganlarga (Suggested videos) chiqaradi."
  },
  {
    tactic: "A/B Muqova (Thumbnail) va Sarlavha Testlash",
    description: "Birinchi 48 soatda CTR 6% dan past bo'lsa, zudlik bilan sarlavhadagi so'zni va muqova rangini o'zgartirish.",
    expectedImpact: "Ko'rishlar sonini o'rtacha 40% ga saqlab qoladi."
  },
  {
    tactic: "Hamkorlikdagi Podkastlar (Biznesmenlar bilan)",
    description: "Taniqli tadbirkorlarni FinCo studiyasiga taklif qilib, ularning real soliq qiyinchiliklarini tahlil qilish va darslarimizga havola berish.",
    expectedImpact: "Kanalga tayyor to'lovga qobiliyatli biznes auditoriyasini olib kiradi."
  }
];
