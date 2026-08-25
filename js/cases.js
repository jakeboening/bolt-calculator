const STORAGE_KEY = "boltCalculatorCases_v1";
const SESSION_KEY = "boltCalculatorSession_v1";

function readStorage(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch (_error) {
    return fallback;
  }
}

function writeStorage(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch (_error) {
    return false;
  }
}

function createCaseId() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }
  return `case-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function listCases() {
  const store = readStorage(STORAGE_KEY, { cases: [] });
  return store.cases.slice().sort((left, right) => right.savedAt.localeCompare(left.savedAt));
}

function saveCase(caseName, payload) {
  const trimmedName = caseName.trim();
  if (!trimmedName) {
    throw new Error("Enter a case name before saving.");
  }

  const store = readStorage(STORAGE_KEY, { cases: [] });
  const existing = store.cases.find((entry) => entry.caseName.toLowerCase() === trimmedName.toLowerCase());
  const savedCase = {
    id: existing ? existing.id : createCaseId(),
    caseName: trimmedName,
    documentId: payload.documentId,
    title: payload.title,
    inputs: payload.inputs,
    savedAt: new Date().toISOString(),
  };

  store.cases = store.cases.filter((entry) => entry.id !== savedCase.id);
  store.cases.push(savedCase);
  writeStorage(STORAGE_KEY, store);
  saveSession({ activeCaseId: savedCase.id, ...payload });
  return savedCase;
}

function loadCase(caseId) {
  const store = readStorage(STORAGE_KEY, { cases: [] });
  const savedCase = store.cases.find((entry) => entry.id === caseId);
  if (!savedCase) {
    throw new Error("Selected case was not found.");
  }
  saveSession({
    activeCaseId: savedCase.id,
    documentId: savedCase.documentId,
    title: savedCase.title,
    inputs: savedCase.inputs,
  });
  return savedCase;
}

function deleteCase(caseId) {
  const store = readStorage(STORAGE_KEY, { cases: [] });
  store.cases = store.cases.filter((entry) => entry.id !== caseId);
  writeStorage(STORAGE_KEY, store);

  const session = readSession();
  if (session.activeCaseId === caseId) {
    session.activeCaseId = null;
    writeStorage(SESSION_KEY, session);
  }
}

function readSession() {
  return readStorage(SESSION_KEY, null);
}

function saveSession(payload) {
  writeStorage(SESSION_KEY, payload);
}

const EXPORT_FORMAT_VERSION = 1;
const EXPORT_APP_ID = "bolt-calculator";

function sanitizeExportFileName(name, fallback = "bolt-calculator-case") {
  const trimmed = String(name || "").trim();
  const safe = trimmed.replace(/[<>:"/\\|?*\x00-\x1f]/g, "-").replace(/\s+/g, " ").trim();
  return safe || fallback;
}

function buildCaseExportEnvelope(savedCase) {
  return {
    formatVersion: EXPORT_FORMAT_VERSION,
    app: EXPORT_APP_ID,
    exportedAt: new Date().toISOString(),
    case: savedCase,
  };
}

function buildAllCasesExportEnvelope(cases) {
  return {
    formatVersion: EXPORT_FORMAT_VERSION,
    app: EXPORT_APP_ID,
    exportedAt: new Date().toISOString(),
    cases,
  };
}

function downloadJsonFile(filename, payload) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function exportCaseById(caseId) {
  const store = readStorage(STORAGE_KEY, { cases: [] });
  const savedCase = store.cases.find((entry) => entry.id === caseId);
  if (!savedCase) {
    throw new Error("Selected case was not found.");
  }

  const filename = `${sanitizeExportFileName(savedCase.caseName)}.json`;
  downloadJsonFile(filename, buildCaseExportEnvelope(savedCase));
  return savedCase;
}

function exportAllCases() {
  const cases = listCases();
  if (!cases.length) {
    throw new Error("No saved cases to export.");
  }

  const stamp = new Date().toISOString().slice(0, 10);
  downloadJsonFile(`bolt-calculator-cases-${stamp}.json`, buildAllCasesExportEnvelope(cases));
  return cases.length;
}

function normalizeImportedCase(rawCase) {
  if (!rawCase || typeof rawCase !== "object") {
    throw new Error("File does not contain a case.");
  }
  const caseName = String(rawCase.caseName || "").trim();
  if (!caseName) {
    throw new Error("Imported case is missing a name.");
  }
  if (!rawCase.inputs || typeof rawCase.inputs !== "object") {
    throw new Error("Imported case is missing inputs.");
  }
  return {
    caseName,
    documentId: rawCase.documentId,
    title: rawCase.title,
    inputs: rawCase.inputs,
  };
}

function importCasesFromEnvelope(envelope) {
  if (!envelope || typeof envelope !== "object") {
    throw new Error("File is not a valid bolt-calculator export.");
  }
  if (envelope.app && envelope.app !== EXPORT_APP_ID) {
    throw new Error(`File is from a different app ("${envelope.app}").`);
  }

  const rawCases = Array.isArray(envelope.cases)
    ? envelope.cases
    : envelope.case
      ? [envelope.case]
      : null;
  if (!rawCases || !rawCases.length) {
    throw new Error("File does not contain any cases to import.");
  }

  return rawCases.map((rawCase) => {
    const normalized = normalizeImportedCase(rawCase);
    return saveCase(normalized.caseName, normalized);
  });
}

function exportCaseSnapshot(caseName, payload) {
  const trimmedName = caseName.trim();
  if (!trimmedName) {
    throw new Error("Enter a case name before exporting.");
  }

  const savedCase = {
    id: null,
    caseName: trimmedName,
    documentId: payload.documentId,
    title: payload.title,
    inputs: payload.inputs,
    savedAt: new Date().toISOString(),
  };

  const filename = `${sanitizeExportFileName(trimmedName)}.json`;
  downloadJsonFile(filename, buildCaseExportEnvelope(savedCase));
  return savedCase;
}

window.BoltCalcCases = {
  listCases,
  saveCase,
  loadCase,
  deleteCase,
  readSession,
  saveSession,
  exportCaseById,
  exportAllCases,
  exportCaseSnapshot,
  importCasesFromEnvelope,
};
