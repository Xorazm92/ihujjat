/**
 * O'zbekiston soliq tizimi va tadbirkorlik hisob-kitoblari bo'yicha sof hisoblash funksiyalari
 * FinCo Buxgalteriya video darslarida va interaktiv kalkulyatorida ishlatiladi.
 */

export interface TaxCalculationInput {
  annualRevenueUZS: number; // Yillik aylanma (so'm)
  expenseRatePercent: number; // Xarajatlar ulushi (0 - 90%)
  hasOfficialExpenses: boolean; // Xarajatlar rasmiy hujjat bilan tasdiqlanganmi?
  employeesCount: number; // Xodimlar soni
  averageSalaryUZS: number; // O'rtacha oylik maosh (so'm)
  businessType: 'YATT' | 'MCHJ' | 'SELF_EMPLOYED'; // Tashkiliy huquqiy shakl
}

export interface TaxCalculationResult {
  recommendedSystem: 'AYLANMA_SOLIQ' | 'QQS_VA_FOYDA' | 'YATT_QATIY' | 'SELF_EMPLOYED_ZERO';
  turnoverTax: number;
  vatTax: number;
  profitTax: number;
  dividendTax: number;
  salaryTaxes: number;
  totalTaxBurden: number;
  effectiveTaxRatePercent: number;
  isOverOneBillion: boolean;
  keyWarning: string;
  savingsTips: string[];
}

export const ONE_BILLION_UZS = 1_000_000_000;
export const TURNOVER_TAX_RATE = 0.04; // 4% aylanmadan olinadigan soliq (bazaviy stavka)
export const VAT_RATE = 0.12; // 12% QQS stavkasi
export const PROFIT_TAX_RATE = 0.15; // 15% Foyda solig'i stavkasi
export const DIVIDEND_TAX_RATE = 0.05; // 5% Dividend solig'i
export const JSHSHDS_RATE = 0.12; // 12% JShShDS (daromad solig'i)
export const SOCIAL_TAX_RATE = 0.12; // 12% Ijtimoiy soliq (xususiy korxonalar uchun)

export function calculateBusinessTaxes(input: TaxCalculationInput): TaxCalculationResult {
  const {
    annualRevenueUZS,
    expenseRatePercent,
    hasOfficialExpenses,
    employeesCount,
    averageSalaryUZS,
    businessType,
  } = input;

  const isOverOneBillion = annualRevenueUZS > ONE_BILLION_UZS;
  const annualPayroll = employeesCount * averageSalaryUZS * 12;
  const salaryTaxes = annualPayroll * (JSHSHDS_RATE + SOCIAL_TAX_RATE);

  // Xarajatlar
  const expensesAmount = (annualRevenueUZS * Math.min(Math.max(expenseRatePercent, 0), 95)) / 100;
  const validExpenses = hasOfficialExpenses ? expensesAmount : 0;

  let recommendedSystem: TaxCalculationResult['recommendedSystem'] = 'AYLANMA_SOLIQ';
  let turnoverTax = 0;
  let vatTax = 0;
  let profitTax = 0;
  let dividendTax = 0;
  const savingsTips: string[] = [];
  let keyWarning = '';

  if (businessType === 'SELF_EMPLOYED' && !isOverOneBillion && annualRevenueUZS <= 100_000_000) {
    recommendedSystem = 'SELF_EMPLOYED_ZERO';
    turnoverTax = 0;
    keyWarning = "O'zini o'zi band qilganlar uchun daromad solig'i 0%. Faqat yilda 1 marta BHM miqdorida ijtimoiy soliq to'lanadi.";
    savingsTips.push("Xizmat ko'rsatish sohasida bo'lsangiz va aylanmangiz 100 mln so'mgacha bo'lsa, eng tejamkor variant.");
  } else if (!isOverOneBillion) {
    // 1 milliardgacha - Aylanmadan olinadigan soliq yoki QQS ixtiyoriy
    turnoverTax = annualRevenueUZS * TURNOVER_TAX_RATE;
    
    // QQS va Foyda solig'i hisobi (taqqoslash uchun)
    // Soddalashtirilgan QQS: Aylanma * 12% - Kiruvchi QQS (agar xarajatlar rasmiy bo'lsa)
    const inputVat = hasOfficialExpenses ? (validExpenses * VAT_RATE) / (1 + VAT_RATE) : 0;
    const outputVat = (annualRevenueUZS * VAT_RATE) / (1 + VAT_RATE);
    const estVat = Math.max(0, outputVat - inputVat);
    
    const profitBeforeTax = Math.max(0, annualRevenueUZS - validExpenses - annualPayroll);
    const estProfitTax = profitBeforeTax * PROFIT_TAX_RATE;

    const netProfit = profitBeforeTax - estProfitTax;
    const estDividendTax = businessType === 'MCHJ' ? Math.max(0, netProfit * DIVIDEND_TAX_RATE) : 0;

    const generalRegimeTotal = estVat + estProfitTax + estDividendTax;

    if (hasOfficialExpenses && expenseRatePercent >= 75 && generalRegimeTotal < turnoverTax) {
      recommendedSystem = 'QQS_VA_FOYDA';
      vatTax = estVat;
      profitTax = estProfitTax;
      dividendTax = estDividendTax;
      keyWarning = "Xarajatlaringiz yuqori (75%+) va barchasi rasmiy bo'lgani uchun QQS tizimida kamroq soliq to'laysiz!";
      savingsTips.push("Kiruvchi QQS hisob-fakturalarini to'liq Didox orqali qabul qilib hisobga oling.");
    } else {
      recommendedSystem = 'AYLANMA_SOLIQ';
      keyWarning = "Yillik 1 milliard so'mgacha bo'lgan aylanmada 4% Aylanma solig'i eng sodda va xavfsiz tizimdir.";
      savingsTips.push("Soliq hisobotlari soddalashtirilgan, kameral tekshiruv xavfi kamroq.");
      if (businessType === 'MCHJ') {
        const netAfterTurnover = annualRevenueUZS - turnoverTax - validExpenses - annualPayroll;
        dividendTax = Math.max(0, netAfterTurnover * DIVIDEND_TAX_RATE);
      }
    }
  } else {
    // 1 milliarddan yuqori - Qonunan QQS va Foyda solig'iga o'tish MAJBURIY!
    recommendedSystem = 'QQS_VA_FOYDA';
    const inputVat = hasOfficialExpenses ? (validExpenses * VAT_RATE) / (1 + VAT_RATE) : 0;
    const outputVat = (annualRevenueUZS * VAT_RATE) / (1 + VAT_RATE);
    vatTax = Math.max(0, outputVat - inputVat);

    const profitBeforeTax = Math.max(0, annualRevenueUZS - validExpenses - annualPayroll);
    profitTax = profitBeforeTax * PROFIT_TAX_RATE;

    const netProfit = profitBeforeTax - profitTax;
    dividendTax = businessType === 'MCHJ' ? Math.max(0, netProfit * DIVIDEND_TAX_RATE) : 0;

    keyWarning = "DIQQAT: Aylanmangiz 1 milliard so'mdan oshgan! Soliq Kodeksiga asosan umumiy soliq tizimiga (QQS 12% + Foyda 15%) o'tish shart.";
    if (!hasOfficialExpenses) {
      savingsTips.push("ENG KATTA XAVF: Hujjatlashtirilmagan xarajatlar foyda solig'idan chegirilmaydi! Zudlik bilan barcha ta'minotchilardan Didox orqali E-hisobvaraq faktura talab qiling.");
    } else {
      savingsTips.push("Barcha rasmiy xarajatlarni Foyda solig'i bazasidan chegirib, soliqni 30-40% gacha qonuniy kamaytirish mumkin.");
    }
  }

  const totalTaxBurden = turnoverTax + vatTax + profitTax + dividendTax + salaryTaxes;
  const effectiveTaxRatePercent = annualRevenueUZS > 0 
    ? Math.round((totalTaxBurden / annualRevenueUZS) * 1000) / 10 
    : 0;

  return {
    recommendedSystem,
    turnoverTax: Math.round(turnoverTax),
    vatTax: Math.round(vatTax),
    profitTax: Math.round(profitTax),
    dividendTax: Math.round(dividendTax),
    salaryTaxes: Math.round(salaryTaxes),
    totalTaxBurden: Math.round(totalTaxBurden),
    effectiveTaxRatePercent,
    isOverOneBillion,
    keyWarning,
    savingsTips,
  };
}
