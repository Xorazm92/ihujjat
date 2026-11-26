import { Clock, Compass, Film, Flame, Smartphone } from 'lucide-react';
import { YOUTUBE_VIRAL_FORMATS } from '@/entities/competitor';
import { YOUTUBE_GROWTH_TACTICS } from '@/entities/episode';
import { Badge, CopyButton, PageHeader, SectionTitle } from '@/shared/ui/primitives';

const HOOK_FORMULAS = [
  { type: 'Qo‘rquv & ogohlantirish', formula: '«Agar siz [faoliyat] bilan shug‘ullansangiz va [xato] qilsangiz, soliq idorasi [katta jarima] yozishi mumkin...»', example: "«Agar siz kiyim-kechak do‘koni egasi bo‘lsangiz va xaridorga 1% keshbek chekini bermagan bo‘lsangiz, Soliq Hamkor orqali korxonangizga 10 million so‘m jarima kelishi aniq. Mana buni oldini olish yo‘li...»" },
  { type: 'Tejash & qiziqish', formula: '«Ko‘pchilik [X] deb o‘ylaydi, ammo aslida [Y] orqali [Z so‘m] tejash mumkin...»', example: "«Ko‘pchilik 4% aylanma solig‘i eng arzon deb o‘ylaydi. Lekin siz ulgurji savdoda bo‘lsangiz, QQS tizimiga o‘tib oyiga kamida $2,000 tejashingiz mumkin. Keling, hisoblab ko‘ramiz!»" },
  { type: 'Fosh qilish & nazorat', formula: '«Buxgalteringiz sizga hech qachon aytmaydigan [raqam] ta narsa...»', example: "«Buxgalteringiz sizga hech qachon aytmaydigan 5 ta sir: E-imzo fleshkangizni berib qo‘yganingizda, aslida qanday qilib o‘z nomingizdan soxta fakturalar imzolanayotgan bo‘lishi mumkin...»" },
  { type: 'Aniq keys & natija', formula: '«Biz [biznes turi]ga [raqam so‘m] jarimadan qutulishga qanday yordam berdik...»', example: "«Toshkentdagi mebel ishlab chiqaruvchi korxonaga 120 million so‘mlik talabnoma kelgandi. FinCo buxgalterlari bor-yo‘g‘i 3 ta hujjat orqali bu jarimani 0 ga tushirdi. Buni qanday qildik?»" },
];
const SHORTS = [
  ['00–05 s', 'Vizual va ovozli shok xuk', "Qo‘lda pul yoki inkasso xabari, kameraga yaqinlashish, 'BU XATO BIZNESINGIZNI YO'Q QILADI!'"],
  ['05–25 s', 'Muammoning mohiyati', 'Didox skrinshoti, kartadan pul yechish xatosi, oddiy tushunarli misol'],
  ['25–45 s', 'Qonuniy yechim', 'Soliq Kodeksi moddasi, FinCo tavsiyasi (masalan, 5% dividend yoki qarzni qaytarish)'],
  ['45–55 s', 'CTA va uzun videoga yo‘naltirish', "«To‘liq 18 daqiqalik darsni kanalimizda tomosha qiling, havola pastdagi 'Related Video‘da!»"],
];

export function FormatsPage() {
  return (
    <>
      <PageHeader eyebrow="FinCo media" title="Virusli formatlar"
        description="Buxgalteriya mavzusini zerikarli bo‘lmaydigan qilish: 4 ta yangi format, isbotlangan xuk formulalari va Shorts voronkasi." />
      <SectionTitle icon={Film}>4 ta yangi video format</SectionTitle>
      <div className="grid gap-4 md:grid-cols-2">
        {YOUTUBE_VIRAL_FORMATS.map((f, i) => (
          <article key={f.formatName} className="card flex flex-col p-5">
            <div className="flex items-center gap-2"><Badge tone="media">Format {i + 1}</Badge><Badge><Clock className="size-3" />{f.duration}</Badge></div>
            <h3 className="mt-3 font-semibold">{f.formatName}</h3>
            <p className="mt-3 rounded-xl bg-sunken p-3 text-sm italic leading-relaxed">{f.hookPattern}</p>
            <p className="mt-3 text-sm text-muted"><span className="font-medium text-ink">Vizual: </span>{f.visualStyle}</p>
            <p className="mt-1.5 flex-1 text-sm text-muted"><span className="font-medium text-ink">Nega ishlaydi: </span>{f.whyItWorks}</p>
            <div className="mt-4"><CopyButton text={f.hookPattern} label="Xukni nusxalash" /></div>
          </article>
        ))}
      </div>

      <div className="mt-8"><SectionTitle icon={Flame}>Isbotlangan xuk formulalari</SectionTitle></div>
      <div className="grid gap-4 md:grid-cols-2">
        {HOOK_FORMULAS.map((h) => (
          <div key={h.type} className="card p-5">
            <p className="text-sm font-semibold">{h.type}</p>
            <p className="mt-2 font-mono text-xs text-media">{h.formula}</p>
            <p className="mt-3 text-sm text-muted">{h.example}</p>
          </div>
        ))}
      </div>

      <div className="mt-8"><SectionTitle icon={Smartphone} aside={<Badge tone="media">Har darsdan 3 ta Shorts</Badge>}>Shorts / Reels voronkasi (55 s)</SectionTitle></div>
      <ol className="grid gap-3 md:grid-cols-4">
        {SHORTS.map(([time, focus, action], i) => (
          <li key={time} className="card p-4">
            <div className="flex items-center justify-between"><span className="font-mono text-xs text-media">{time}</span><span className="text-xs text-faint">{i + 1}-qadam</span></div>
            <p className="mt-2 text-sm font-semibold">{focus}</p>
            <p className="mt-1 text-sm text-muted">{action}</p>
          </li>
        ))}
      </ol>

      <div className="mt-8"><SectionTitle icon={Compass}>Kanalni o‘stirish taktikalari</SectionTitle></div>
      <div className="grid gap-4 md:grid-cols-2">
        {YOUTUBE_GROWTH_TACTICS.map((g) => (
          <div key={g.tactic} className="card p-5">
            <p className="text-sm font-semibold">{g.tactic}</p>
            <p className="mt-1.5 text-sm text-muted">{g.description}</p>
            <p className="mt-3 text-xs font-medium text-ok">Kutilgan samara: {g.expectedImpact}</p>
          </div>
        ))}
      </div>
    </>
  );
}
