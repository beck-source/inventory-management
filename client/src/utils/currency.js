// Currency conversion utility
// USD to JPY exchange rate (approximate)
const USD_TO_JPY = 150

export function formatCurrency(amount, currency = 'USD') {
  if (currency === 'JPY') {
    const yenAmount = Math.round(amount * USD_TO_JPY)
    return `¥${yenAmount.toLocaleString('ja-JP')}`
  }
  // Default USD
  return `$${amount.toLocaleString('en-US', { maximumFractionDigits: 0 })}`
}

export function formatCurrencyWithDecimals(amount, currency = 'USD', decimals = 0) {
  if (currency === 'JPY') {
    const yenAmount = Math.round(amount * USD_TO_JPY)
    return `¥${yenAmount.toLocaleString('ja-JP')}`
  }
  // Default USD
  return `$${amount.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`
}

// Short axis-style label (e.g. $800K, ¥120M). Converts from USD first.
export function formatCompactCurrency(amount, currency = 'USD') {
  const isJpy = currency === 'JPY'
  const value = isJpy ? Math.round(amount * USD_TO_JPY) : amount
  const compact = new Intl.NumberFormat(isJpy ? 'ja-JP' : 'en-US', {
    notation: 'compact',
    maximumFractionDigits: 1
  }).format(value)
  return `${isJpy ? '¥' : '$'}${compact}`
}

export function convertAmount(amount, currency = 'USD') {
  if (currency === 'JPY') {
    return Math.round(amount * USD_TO_JPY)
  }
  return amount
}
