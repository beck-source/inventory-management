// Characters that make Excel/Sheets treat a text cell as a formula
const FORMULA_PREFIX = /^[=+\-@\t\r]/;

const escapeCell = (value) => {
  if (value === null || value === undefined) return "";
  // Numbers are written as-is so they stay numeric (negatives must not be prefixed)
  if (typeof value === "number") return String(value);

  let text = String(value);
  // Formula injection guard: a leading quote forces spreadsheets to read it as text
  if (FORMULA_PREFIX.test(text)) text = `'${text}`;

  // RFC 4180: quote fields containing comma, quote, CR or LF; double embedded quotes
  if (/[",\r\n]/.test(text)) text = `"${text.replace(/"/g, '""')}"`;
  return text;
};

export const toCsv = (headers, rows) => {
  return [headers, ...rows]
    .map((row) => row.map(escapeCell).join(","))
    .join("\r\n");
};

export const downloadCsv = (filename, csvString) => {
  // UTF-8 BOM so Excel detects the encoding and renders Japanese text correctly
  const blob = new Blob(["﻿", csvString], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};
