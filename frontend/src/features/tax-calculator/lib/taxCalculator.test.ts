import test from 'node:test';
import assert from 'node:assert/strict';
import { calculateBusinessTaxes } from './taxCalculator';

test('Under 1B revenue with low expense recommends Turnover Tax (4%)', () => {
  const result = calculateBusinessTaxes({
    annualRevenueUZS: 500_000_000,
    expenseRatePercent: 40,
    hasOfficialExpenses: true,
    employeesCount: 2,
    averageSalaryUZS: 4_000_000,
    businessType: 'MCHJ',
  });

  assert.equal(result.isOverOneBillion, false);
  assert.equal(result.recommendedSystem, 'AYLANMA_SOLIQ');
  assert.equal(result.turnoverTax, 20_000_000); // 500M * 4%
  assert.equal(result.vatTax, 0);
  assert.ok(result.totalTaxBurden > 20_000_000); // turnover + salary + dividend
});

test('Over 1B revenue triggers mandatory VAT and profit tax regime', () => {
  const result = calculateBusinessTaxes({
    annualRevenueUZS: 1_500_000_000,
    expenseRatePercent: 70,
    hasOfficialExpenses: true,
    employeesCount: 5,
    averageSalaryUZS: 5_000_000,
    businessType: 'MCHJ',
  });

  assert.equal(result.isOverOneBillion, true);
  assert.equal(result.recommendedSystem, 'QQS_VA_FOYDA');
  assert.equal(result.turnoverTax, 0);
  assert.ok(result.vatTax > 0);
  assert.ok(result.profitTax > 0);
  assert.match(result.keyWarning, /DIQQAT: Aylanmangiz 1 milliard so'mdan oshgan/);
});

test('Self employed under 100M has zero turnover tax', () => {
  const result = calculateBusinessTaxes({
    annualRevenueUZS: 80_000_000,
    expenseRatePercent: 10,
    hasOfficialExpenses: false,
    employeesCount: 0,
    averageSalaryUZS: 0,
    businessType: 'SELF_EMPLOYED',
  });

  assert.equal(result.recommendedSystem, 'SELF_EMPLOYED_ZERO');
  assert.equal(result.turnoverTax, 0);
});
