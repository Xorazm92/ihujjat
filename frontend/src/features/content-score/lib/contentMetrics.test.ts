import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluateTitleStrength, evaluateHook } from './contentMetrics';

test('evaluateTitleStrength gives high score for strong YouTube accounting title', () => {
  const result = evaluateTitleStrength('1 milliard aylanmadan keyin nima bo\'ladi? QQSga o\'tishdagi 5 ta xavfli xato');
  assert.ok(result.ctrScore >= 80);
  assert.equal(result.rating, 'Juda Kuchli');
  assert.equal(result.hasNumber, true);
  assert.equal(result.hasUrgencyOrWarning, true);
  assert.equal(result.hasFinanceKeyword, true);
});

test('evaluateTitleStrength identifies weak titles', () => {
  const result = evaluateTitleStrength('Buxgalteriya haqida');
  assert.ok(result.ctrScore < 50);
  assert.equal(result.rating, 'Zaif');
  assert.ok(result.suggestions.length > 0);
});

test('evaluateHook penalizes intro cliches like salom barchaga', () => {
  const badHook = evaluateHook("Salom barchaga, kanalimizga xush kelibsiz. Obuna bo‘ling va qo‘ng‘iroqchani bosing.");
  assert.ok(badHook.hookStrengthScore <= 40);
  assert.ok(badHook.weaknesses.some(w => w.includes('XATO')));

  const goodHook = evaluateHook('Agar siz tadbirkor bo\'lsangiz va hisobingizdan 50 mln so\'mni shunchaki kartaga o\'tkazgan bo\'lsangiz, soliq qanday tekshiradi? Bugun buni ko\'rib chiqamiz.');
  assert.ok(goodHook.hookStrengthScore >= 75);
  assert.ok(goodHook.strengths.length >= 2);
});
