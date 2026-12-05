import { describe, expect, it } from 'vitest';
import { formatCurrency, formatNumber, formatPercent, formatRoas } from './format';

describe('format helpers', () => {
  it('formats currency safely including nulls', () => {
    expect(formatCurrency(1234.5, 'USD')).toBe('USD 1,234.50');
    expect(formatCurrency(null, 'USD')).toBe('N/A');
  });

  it('formats numbers, percentages, and ROAS', () => {
    expect(formatNumber(158900)).toBe('158,900');
    expect(formatNumber(1.4238, 2)).toBe('1.42');
    expect(formatNumber(null)).toBe('N/A');
    expect(formatPercent(2.456)).toBe('2.46%');
    expect(formatPercent(null)).toBe('N/A');
    expect(formatRoas(4.158)).toBe('4.16x');
    expect(formatRoas(null)).toBe('N/A');
  });
});
