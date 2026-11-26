export interface CompetitorChannel {
  name: string;
  handle: string;
  subscribersApprox: string;
  focusAudience: 'Buxgalterlar' | 'Tadbirkorlar' | 'Aholisi / Umumiy' | 'Abituriyentlar / Talabalar' | "Ta'lim / Yoshlar";
  strengths: string[];
  weaknesses: string[];
  topVideoTopics: string[];
  commentInsights: string[];
  finCoOpportunity: string;
}

export const COMPETITOR_ANALYSIS_DATA: CompetitorChannel[] = [
  {
    name: "Soliq qo'mitasi Rasmiy Kanali",
    handle: "@soliqqomitasi",
    subscribersApprox: "240,000+",
    focusAudience: "Aholisi / Umumiy",
    strengths: [
      "Birinchi manba va rasmiy yangiliklar tezkor chiqadi",
      "Qonuniy hujjatlar va my.soliq.uz o'zgarishlari to'g'ridan-to'g'ri ko'rsatiladi",
      "Katta davlat auditoriyasi va ishonch"
    ],
    weaknesses: [
      "Juda byurokratik va quruq rasmiy tilda gapiriladi",
      "Tadbirkor manfaatini emas, faqat jazolash va majburiyatlarni ko'rsatadi",
      "Videolar montaji zerikarli, dinamika va xuklar yo'q",
      "Izohlarga (kommentlarga) deyarli javob berilmaydi"
    ],
    topVideoTopics: [
      "YATT va o'zini o'zi band qilish bo'yicha yangi tartiblar",
      "E-aktiv tizimi va tovarlar hisobi",
      "QQS hisobotini topshirish muddati",
      "Soliq to'lamaganlik uchun moliyaviy sanksiyalar"
    ],
    commentInsights: [
      "«Biznes yuritish qiyinlashib ketdi, nima uchun hamma narsaga chek urish kerak?»",
      "«Didoxda tushunarsiz xato chiqyapti, hech kim javob bermaydi!»",
      "«Aylanmam 1 mlrdga yetmagan bo'lsa ham QQS to'lashim kerakmi?»"
    ],
    finCoOpportunity: "Soliq qo'mitasining og'ir va tushunarsiz qonunlarini tadbirkorlar uchun 'oddiy odamlar tiliga' tarjima qilish, ularni himoyalash va soliqni qonuniy kamaytirish sirlarini ochish."
  },
  {
    name: "Otabek Kadirov (Buxgalteriya & 1C)",
    handle: "@otabek_kadirov",
    subscribersApprox: "85,000+",
    focusAudience: "Buxgalterlar",
    strengths: [
      "1C dasturida amaliy tugmalarni bosishni noldan ko'rsatadi",
      "Soliq hisobotlari formalarini to'ldirish bo'yicha batafsil qo'llanmalar",
      "Buxgalter talabalar orasida yuqori obro'"
    ],
    weaknesses: [
      "Kontent tadbirkor (biznes egasi) uchun emas, aynan operator buxgalterlar uchun",
      "Videolar juda uzun (40-60 daqiqa), dinamika past",
      "Biznes egasi qanday qilib buxgalterni nazorat qilishi haqida strategiya yo'q"
    ],
    topVideoTopics: [
      "1C 8.3 dasturida ish haqi hisoblash",
      "Aylanmadan olinadigan soliq hisoboti 2026",
      "Boshlang'ich buxgalteriya darslari",
      "QQS hisoboti to'ldirish amaliyoti"
    ],
    commentInsights: [
      "«Men rahbarman, menga 1C o'rganish kerak emas, qanday tekshirishni ayting!»",
      "«Buxgalterim hisobotni noto'g'ri topshirib ketibdi, endi nima qilay?»",
      "«Qaysi soliq rejimi korxonamga arzon tushadi?»"
    ],
    finCoOpportunity: "FinCo biznes egalariga qaratilgan: 'Siz buxgalter bo'lishingiz shart emas — siz buxgalteringiz pulingizni kuydirmasligini nazorat qilsangiz kifoya' shiorini ilgari surish."
  },
  {
    name: "Afzal Raximov | Milliy Hisobchi",
    handle: "@milliyhisobchi",
    subscribersApprox: "60,000+",
    focusAudience: "Buxgalterlar",
    strengths: [
      "Soliq kodeksi moddalarini chuqur tahlil qiladi",
      "Elektron hujjat aylanishi (Didox, E-faktura) amaliyotlari yaxshi tushuntirilgan",
      "Ekspertlik darajasi baland"
    ],
    weaknesses: [
      "Vizual kadrlar statik (asosan ekran yozuvi yoki bir xil rakurs)",
      "YouTube algoritmlari talab qiladigan kuchli xuklar va sarlavhalar yetishmaydi",
      "Marketing va savdo voronkasi (funnel) yaxshi yo'lga qo'yilmagan"
    ],
    topVideoTopics: [
      "Soliq tekshiruvlaridan qanday o'tish kerak?",
      "Elektron hisobvaraq-fakturalardagi tuzatishlar",
      "Foyda solig'i hisobi va chegirmalar",
      "QQS to'lovchisi guvohnomasini olish tartibi"
    ],
    commentInsights: [
      "«Kameral tekshiruvdan xat keldi, javob yozishga shablon bormi?»",
      "«Ta'minotchi faktura yubormayapti, xarajatni qanday hisobga olaman?»"
    ],
    finCoOpportunity: "Har bir videoga yuklab olinadigan bepul cheklistlar (Talabnomaga javob shabloni, 7 kunlik buxgalteriya auditi) qo'shib, kuchli lead magnet yaratish."
  },
  {
    name: "Murod Muxamedjanov (Soliq & Biznes)",
    handle: "@murod_muxamedjanov",
    subscribersApprox: "45,000+",
    focusAudience: "Tadbirkorlar",
    strengths: [
      "Tadbirkorlarning tilida gapiradi, real keyslar keltiradi",
      "Jarimalar va xatolar haqida ochiq aytadi",
      "Xarizmatik nutq va ishonchli prezentatsiya"
    ],
    weaknesses: [
      "Videolar seriyali tizimga solinmagan (tartibsiz mavzular)",
      "10 darslik to'liq bepul poydevor kursi yo'q",
      "YouTube Shorts va Reels orqali uzun videolarga trafik olib kirish sust"
    ],
    topVideoTopics: [
      "Tadbirkorlarning soliqdagi eng katta 5 ta xatosi",
      "Qaysi paytda MCHJ ochish kerak?",
      "Soliq optimizatsiyasi nima va u qanday qilinadi?"
    ],
    commentInsights: [
      "«Aynan shunday tushunarli tushuntiradigan mutaxassis qidirayotgandim!»",
      "«Biznesim uchun konsultatsiya qanday olsam bo'ladi?»"
    ],
    finCoOpportunity: "Universe Group singari 10 qismli, kino darajasidagi estetik montaj, B-roll va bosqichma-bosqich mini-kurs yaratish orqali sohada mutlaq yetakchiga aylanish."
  },
  {
    name: "Universe Group (Taqdim etilgan andoza tahlili)",
    handle: "@universe_group",
    subscribersApprox: "Andoza (10 Dars)",
    focusAudience: "Ta'lim / Yoshlar",
    strengths: [
      "10 ta qismdan iborat mukammal savdo voronkasi (Video Funnel)",
      "Har bir dars alohida mustaqil qimmatga ega, lekin oxirida keyingi qismga qiziqtiradi",
      "Asoschi (Founder) shaxsan gapirib, yuqori ishonch va obro' uyg'otadi",
      "Studiyaning yorug'ligi, grafikasi, infografikasi juda yuqori saviyada"
    ],
    weaknesses: [
      "Ba'zi darslarda konsalting xizmati haddan tashqari to'g'ridan-to'g'ri sotiladi",
      "Izohlarda savollarga faqat 'ofisimizga keling' deb javob beriladi"
    ],
    topVideoTopics: [
      "Uilyam va Oksfordga qanday kirish mumkin?",
      "Viza va grant olish sirlari",
      "Ota-onalarning eng katta xatosi"
    ],
    commentInsights: [
      "«10 ta darsni bir nafasda ko'rib chiqdim, juda foydali bo'ldi!»",
      "«O'zim qila olmas ekanman, sizlarga murojaat qilaman»"
    ],
    finCoOpportunity: "Aynan mana shu 10 qismli psixologik tuzilmani (Muammo -> Taqqoslash -> Xatolar -> Raqamli Asboblar -> ROI -> Yakuniy Roadmap + FinCo Autsorsing taklifi) O'zbekiston buxgalteriya bozoriga moslash!"
  }
];

export const YOUTUBE_VIRAL_FORMATS = [
  {
    formatName: "Jarima Anatomiyasi (Real Keys)",
    duration: "10-14 daqiqa",
    hookPattern: "«Toshkentdagi kiyim do'koni egasi bitta xato sabab 68 million so'm jarimaga tushdi. Agar sizda ham hisob raqam bo'lsa, xuddi shu xatoni har kuni qilyapsiz...»",
    visualStyle: "Qizil ogohlantiruvchi grafikalar, soliq talabnomasi hujjati ko'rinishi, pul oqimi diagrammasi",
    whyItWorks: "Tadbirkorlarning eng katta qo'rquvi — soliq tekshiruvi va kutilmagan jarima. Haqiqiy keyslar retenshnni 65%+ ushlab turadi."
  },
  {
    formatName: "Soliq Kalkulyatori (Jonli Taqqoslash)",
    duration: "8-12 daqiqa",
    hookPattern: "«100 million so'm foyda qilsangiz, davlatga qancha soliq to'laysiz? YATTda 4 million, MCHJda esa 17 millionmi? Keling, kalkulyatorda jonli hisoblaymiz!»",
    visualStyle: "Ekranda interaktiv Excel yoki FinCo kalkulyatori, raqamlarning real vaqtda o'zgarishi, yashil va qizil summalar",
    whyItWorks: "Tadbirkorlar raqamlarni va o'z cho'ntagidagi pulni sanashni yaxshi ko'radi. Quruq nazariya o'rniga jonli raqamlar ishonch beradi."
  },
  {
    formatName: "Buxgalterni Fosh Qilish (7 ta Nazorat Savoli)",
    duration: "12-15 daqiqa",
    hookPattern: "«Buxgalteringizga oyiga 5-10 million to'layapsiz, lekin u haqiqatan ham korxonangizni himoya qilyaptimi yoki faqat shablon hisobot topshiryaptimi? Ertaga ertalab unga berishingiz kerak bo'lgan 7 ta savol...»",
    visualStyle: "Cheklist grafikasi, ovozli dialoglar, qora-oq 'shubhali holat' kadrlari",
    whyItWorks: "Rahbarlarning 80% buxgalterini qanday tekshirishni bilmaydi. Bu video ularga rahbarlik nazorat qurolini beradi."
  },
  {
    formatName: "Qonuniy Sxemalar (Optimizatsiya vs Qonunbuzarlik)",
    duration: "11-16 daqiqa",
    hookPattern: "«Naqdlashtirish (obnal) qilish 2026-yilda biznesingizni yo'q qiladi. Ammo soliqlarni qonuniy 30% ga kamaytirishning Soliq Kodeksida yozilgan 4 ta yo'li bor...»",
    visualStyle: "Soliq Kodeksi moddalari, 'Qonuniy' (yashil belgi) vs 'Xavfli' (qizil xoch) infografikasi",
    whyItWorks: "Tadbirkor doim xarajatni kamaytirmoqchi, lekin qamoq yoki qora ro'yxatga tushishdan qo'rqadi. FinCo ularga xavfsiz yo'lni ko'rsatadi."
  }
];
