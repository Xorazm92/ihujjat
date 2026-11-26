/**
 * YouTube CTR va Retenshn hisob-kitob algoritmlari
 * Sarlovhalarning jozibadorligi, xuk kuchi va auditoriya e'tiborini tortish ko‘rsatkichlari.
 */

export interface TitleAnalysisResult {
  ctrScore: number; // 0 - 100
  rating: 'Juda Kuchli' | 'Yaxshi' | 'O‘rtacha' | 'Zaif';
  hasNumber: boolean;
  hasUrgencyOrWarning: boolean;
  hasCuriosityOrQuestion: boolean;
  hasFinanceKeyword: boolean;
  charCount: number;
  suggestions: string[];
}

export function evaluateTitleStrength(title: string): TitleAnalysisResult {
  const trimmed = title.trim();
  const lower = trimmed.toLowerCase();
  let score = 40; // baseline

  // Qoidalar va signallar
  const hasNumber = /\d+/.test(trimmed);
  if (hasNumber) score += 15; // masalan: "10 ta xato", "1 milliard", "50 mln"

  const urgencyWords = ['jarima', 'xavf', 'ogohlantirish', 'shoshiling', 'tekshiruv', 'xato', 'yo\'qotish', 'soliq xati', 'talabnoma', 'diqqat'];
  const hasUrgencyOrWarning = urgencyWords.some(w => lower.includes(w));
  if (hasUrgencyOrWarning) score += 15;

  const curiosityWords = ['qanday', 'siri', 'sababi', 'qaysi biri', 'nega', 'to\'g\'rimi', 'haqiqat', 'afsona', 'nima qilish'];
  const hasCuriosityOrQuestion = curiosityWords.some(w => lower.includes(w)) || trimmed.includes('?');
  if (hasCuriosityOrQuestion) score += 15;

  const financeKeywords = ['buxgalter', 'soliq', 'qqs', 'aylanma', 'mchj', 'yatt', 'foyda', 'hisob', 'dividend', 'didox', 'finco', 'pul', 'kassa'];
  const hasFinanceKeyword = financeKeywords.some(w => lower.includes(w));
  if (hasFinanceKeyword) score += 15;

  // Uzunlik bo‘yicha optimallash (40 dan 70 belgiga ideal)
  const charCount = trimmed.length;
  if (charCount >= 40 && charCount <= 75) {
    score += 10;
  } else if (charCount < 25) {
    score -= 15;
  } else if (charCount > 90) {
    score -= 10;
  }

  // Cheklovlar
  const finalScore = Math.min(100, Math.max(10, score));

  let rating: TitleAnalysisResult['rating'] = 'O‘rtacha';
  if (finalScore >= 80) rating = 'Juda Kuchli';
  else if (finalScore >= 65) rating = 'Yaxshi';
  else if (finalScore >= 45) rating = 'O‘rtacha';
  else rating = 'Zaif';

  const suggestions: string[] = [];
  if (!hasNumber) suggestions.push('Sarlovhaga aniq raqam (masalan, 3 ta qadam, 50 mln so\'m, 2026-yil) qo\'shing.');
  if (!hasUrgencyOrWarning && !hasCuriosityOrQuestion) suggestions.push('Qiziqish uyg\'otuvchi savol yoki tadbirkorni hushyor tortiruvchi so\'z qo\'shing.');
  if (!hasFinanceKeyword) suggestions.push('Buxgalteriya yoki soliqqa oid aniq kalit so\'zni (QQS, MCHJ, Soliq, Jarima) qo\'shing.');
  if (charCount < 30) suggestions.push('Sarlovha juda qisqa, YouTube mobil ilovasida to\'liq ma\'no yetib bormasligi mumkin.');

  return {
    ctrScore: finalScore,
    rating,
    hasNumber,
    hasUrgencyOrWarning,
    hasCuriosityOrQuestion,
    hasFinanceKeyword,
    charCount,
    suggestions,
  };
}

export interface HookScoreResult {
  hookStrengthScore: number;
  expectedRetentionSec: number; // 0 - 60s
  strengths: string[];
  weaknesses: string[];
}

export function evaluateHook(hookScript: string): HookScoreResult {
  const trimmed = hookScript.trim();
  const lower = trimmed.toLowerCase();
  let score = 50;
  const strengths: string[] = [];
  const weaknesses: string[] = [];

  if (trimmed.length > 50 && trimmed.length < 350) {
    score += 15;
    strengths.push('Xuk davomiyligi 10-25 soniyaga ideal mos tushadi.');
  } else if (trimmed.length <= 50) {
    score -= 20;
    weaknesses.push('Xuk juda qisqa, tomoshabinni ushlab qolishga ulgurmaydi.');
  } else {
    score -= 10;
    weaknesses.push('Xuk matni juda uzun, dastlabki 15 soniyada fikrni qisqa ifodalash lozim.');
  }

  if (lower.includes('so\'m') || lower.includes('$') || /\d+/.test(trimmed)) {
    score += 15;
    strengths.push('Aniq moliyaviy raqam yoki xarajat tilga olingan.');
  }

  if (lower.includes('agar siz') || lower.includes('sizning korxonangiz') || lower.includes('tadbirkor')) {
    score += 10;
    strengths.push('To\'g\'ridan-to\'g\'ri auditoriyaga (tadbirkorga) qaratilgan.');
  }

  if (lower.includes('salom barchaga') || lower.includes('kanalimizga xush kelibsiz') || lower.includes('obuna bo\'ling')) {
    score -= 25;
    weaknesses.push('XATO: Boshida rasmiy salomlashish yoki kanalga obuna so\'rash odamni zeriktiradi va retenshn tushadi!');
  }

  const finalScore = Math.min(100, Math.max(10, score));
  const expectedRetentionSec = Math.round((finalScore / 100) * 45 + 15);

  return {
    hookStrengthScore: finalScore,
    expectedRetentionSec,
    strengths,
    weaknesses,
  };
}
