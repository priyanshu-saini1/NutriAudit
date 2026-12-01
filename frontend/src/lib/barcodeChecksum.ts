/**
 * Validates GS1 GTIN check digit for standard EAN-8, UPC-A (12), EAN-13, and GTIN-14 barcodes.
 * Returns advisory feedback without blocking manual override for non-standard local pack codes.
 */
export function isValidGtinCheckDigit(digits: string): boolean {
  if (!/^\d{8}$|^\d{12,14}$/.test(digits)) {
    return false;
  }
  const nums = digits.split('').map(Number);
  const checkDigit = nums[nums.length - 1];
  const body = nums.slice(0, -1).reverse();

  let weightedSum = 0;
  for (let i = 0; i < body.length; i += 1) {
    weightedSum += body[i] * (i % 2 === 0 ? 3 : 1);
  }
  const expected = (10 - (weightedSum % 10)) % 10;
  return checkDigit === expected;
}
