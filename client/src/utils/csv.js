// CSV building and download helpers (RFC 4180).

// Strings starting with these characters are executed as formulas by Excel/Sheets
// ("CSV injection"); prefixing a quote makes the spreadsheet treat them as text.
const FORMULA_TRIGGERS = /^[=+\-@\t\r]/

function escapeCell(value) {
  if (value === null || value === undefined) return ''
  // Numbers are written raw so spreadsheets keep them numeric (negatives stay valid)
  if (typeof value === 'number') return Number.isFinite(value) ? String(value) : ''
  let text = String(value)
  if (FORMULA_TRIGGERS.test(text)) text = `'${text}`
  // Quote when the cell contains a delimiter, quote or line break; double inner quotes
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

/**
 * Build CSV text.
 * @param {Array<object>} rows - source records
 * @param {Array<{header: string, value: (row: object) => any}>} columns - column definitions
 * @returns {string} CSV with CRLF line endings
 */
export function toCsv(rows, columns) {
  const lines = [columns.map((c) => escapeCell(c.header)).join(',')]
  for (const row of rows) lines.push(columns.map((c) => escapeCell(c.value(row))).join(','))
  return lines.join('\r\n')
}

/**
 * Trigger a browser download of CSV text.
 * A UTF-8 BOM is prepended so Excel detects the encoding (needed for Japanese names).
 */
export function downloadCsv(filename, csvText) {
  const blob = new Blob(['﻿' + csvText], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  // Revoke after the click has been dispatched so the download can start
  setTimeout(() => URL.revokeObjectURL(url), 0)
}
