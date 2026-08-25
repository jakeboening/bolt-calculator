const MATH_FUNCTIONS = new Set(["cos", "sin", "tan", "sqrt", "exp", "log"]);

// English words used in descriptive provenance formulas (e.g. "316 SST table",
// "At (user specified)"). These should render verbatim, not as a leading
// variable with a subscript ("table" -> "t" + subscript "able").
const PLAIN_WORDS = new Set([
  "table",
  "input",
  "user",
  "specified",
  "catalog",
  "working",
  "load",
  "per",
  "washer",
]);

const IDENTIFIER_PATTERNS = [
  [/^(Δσ)([a-z][a-z0-9,]*)$/],
  [/^(CTE)([a-z][a-z0-9,]*)$/],
  [/^(Δ)([a-z][a-z0-9,]*)$/],
  [/^([στεμβπ])([a-z][a-z0-9,]*)$/],
  [/^([A-Z])([a-z][a-z0-9,]*)$/],
  [/^([a-zμ])([a-z0-9,]*)$/],
];

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatSubscriptParts(subscript) {
  return subscript
    .split(",")
    .map((part) => `<sub>${escapeHtml(part)}</sub>`)
    .join("");
}

function formatIdentifier(identifier) {
  if (!identifier) return "";
  if (MATH_FUNCTIONS.has(identifier)) return escapeHtml(identifier);
  if (/^[A-Z0-9]{3,}$/.test(identifier) && !/[a-z]/.test(identifier)) {
    return escapeHtml(identifier);
  }

  for (const [pattern] of IDENTIFIER_PATTERNS) {
    const match = identifier.match(pattern);
    if (match) {
      return `${escapeHtml(match[1])}${formatSubscriptParts(match[2])}`;
    }
  }

  if (identifier.includes(",")) {
    const [head, ...rest] = identifier.split(",");
    return `${escapeHtml(head)}${formatSubscriptParts(rest.join(","))}`;
  }

  return escapeHtml(identifier);
}

function formatExpression(expression) {
  const segments = expression.split(/(\s+|[^\sA-Za-zΔστεμβπ0-9,]+)/);
  return segments
    .map((segment) => {
      if (!segment) return "";
      if (!/^[A-Za-zΔστεμβπ][A-Za-z0-9,]*$/.test(segment)) {
        return escapeHtml(segment);
      }
      if (PLAIN_WORDS.has(segment.toLowerCase())) {
        return escapeHtml(segment);
      }
      return formatIdentifier(segment);
    })
    .join("");
}

function formatFormula(formula) {
  if (!formula) return "";
  if (formula === "input") return "input";

  // Text wrapped in ⟦ ⟧ is literal (e.g. material names like "Inconel 718")
  // and rendered verbatim; everything else runs through the symbol formatter.
  return String(formula)
    .split(/⟦([^⟧]*)⟧/)
    .map((part, index) => (index % 2 === 1 ? escapeHtml(part) : formatExpression(part)))
    .join("");
}

window.BoltCalcFormat = {
  formatIdentifier,
  formatFormula,
};
