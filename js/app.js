(function () {
  function getData() {
    return window.BoltCalcData || {};
  }

  function getCalculator() {
    return window.BoltCalc || {};
  }

  function getMaterialsApi() {
    return window.BoltCalcMaterials || {};
  }

  function getCasesApi() {
    return window.BoltCalcCases || {};
  }

  const form = document.getElementById("calculator-form");
  const summaryEl = document.getElementById("summary-panel");
  const resultsBody = document.getElementById("results-body");
  const caseStatusEl = document.getElementById("case-status");
  const caseSelectEl = document.getElementById("case-select");
  const derivedCaseNameEl = document.getElementById("derived-case-name");
  const documentIdEl = document.getElementById("document-id");
  const titleEl = document.getElementById("document-title");

  const materialSelectIds = ["materialBolt", "materialFlange", "materialWasher"];

  const numberFields = [
    "q",
    "odPi",
    "dFod",
    "dFid",
    "poisson",
    "tInitial",
    "tFinal",
    "lWasher",
    "lFlange",
    "nBolts",
    "dThd",
    "pThd",
    "beta",
    "dHead",
    "muThread",
    "muHead",
    "torque",
    "torqueUncertainty",
    "lHousingThread",
  ];

  const optionalNumberFields = ["bnutOd", "customTensileArea", "customWasherOd", "customWasherId", "customWasherThickness"];
  const bellevilleRowsEl = document.getElementById("belleville-rows");
  const addBellevilleButton = document.getElementById("add-belleville");
  const washerTypeEl = document.getElementById("washerType");
  const boltTypeEl = document.getElementById("boltType");
  const bnutOdFieldEl = document.getElementById("bnut-od-field");
  const customWasherPanelEl = document.getElementById("custom-washer-panel");
  const bellevillePanelEl = document.getElementById("belleville-panel");
  const lWasherFieldEl = document.getElementById("lWasher-field");

  function formatNumber(value, digits = 3) {
    if (value == null || Number.isNaN(value)) return "—";
    const abs = Math.abs(value);
    if (abs !== 0 && (abs >= 1e6 || abs < 1e-2)) return value.toExponential(3);
    return value.toLocaleString(undefined, { maximumFractionDigits: digits });
  }

  function populateSelect(id, options, selected) {
    const select = document.getElementById(id);
    if (!select) return;

    const safeOptions = Array.isArray(options) && options.length > 0 ? options : Array.from(select.options).map((option) => option.value);
    if (!safeOptions.length) return;

    select.innerHTML = "";
    for (const optionValue of safeOptions) {
      const option = document.createElement("option");
      option.value = optionValue;
      option.textContent = optionValue;
      select.appendChild(option);
    }

    if (selected && safeOptions.includes(selected)) {
      select.value = selected;
    } else if (safeOptions.length) {
      select.value = safeOptions[0];
    }
  }

  function deriveCaseName(documentId, title) {
    return [String(documentId || "").trim(), String(title || "").trim()].filter(Boolean).join(" ").trim();
  }

  function readMetadata() {
    return {
      documentId: documentIdEl.value.trim(),
      title: titleEl.value.trim(),
    };
  }

  function readOptionalNumber(field) {
    const raw = document.getElementById(field).value;
    return raw === "" ? null : Number(raw);
  }

  function updateBoltTypePanels(boltType = boltTypeEl?.value || "bolt") {
    if (bnutOdFieldEl) bnutOdFieldEl.hidden = boltType !== "bnut";
  }

  function updateWasherModePanels(washerType = washerTypeEl?.value || "custom") {
    const isBelleville = washerType === "belleville";
    if (customWasherPanelEl) customWasherPanelEl.hidden = isBelleville;
    if (bellevillePanelEl) bellevillePanelEl.hidden = !isBelleville;
    if (lWasherFieldEl) lWasherFieldEl.hidden = !isBelleville;
  }

  function readBellevilleWashers() {
    if (!bellevilleRowsEl) return [];

    const washers = [];
    for (const row of bellevilleRowsEl.querySelectorAll(".belleville-row")) {
      const rateRaw = row.querySelector(".belleville-rate").value;
      const workingRaw = row.querySelector(".belleville-working-load").value;
      const flatRaw = row.querySelector(".belleville-flat-load").value;
      if (rateRaw === "" && workingRaw === "" && flatRaw === "") continue;

      const springRate = rateRaw === "" ? null : Number(rateRaw);
      if (springRate != null && (springRate <= 0 || Number.isNaN(springRate))) continue;

      const entry = {
        count: Math.max(1, Number(row.querySelector(".belleville-count").value) || 1),
        arrangement: row.querySelector(".belleville-arrangement").value,
      };

      if (springRate != null && springRate > 0) entry.springRate = springRate;
      if (workingRaw !== "") {
        const workingLoad = Number(workingRaw);
        if (workingLoad > 0 && !Number.isNaN(workingLoad)) entry.workingLoad = workingLoad;
      }
      if (flatRaw !== "") {
        const flatLoad = Number(flatRaw);
        if (flatLoad > 0 && !Number.isNaN(flatLoad)) entry.flatLoad = flatLoad;
      }

      washers.push(entry);
    }

    return washers;
  }

  function createBellevilleRow(entry = { springRate: "", workingLoad: "", flatLoad: "", count: 1, arrangement: "series" }) {
    const row = document.createElement("div");
    row.className = "belleville-row";
    row.innerHTML = `
      <label>
        <span class="field-label">Spring rate <span class="units">N/mm per washer</span></span>
        <input class="belleville-rate" type="number" step="any" min="0" placeholder="Rate" value="${entry.springRate ?? ""}" />
      </label>
      <label>
        <span class="field-label">Working load <span class="units">N per washer</span></span>
        <input class="belleville-working-load" type="number" step="any" min="0" placeholder="Working load" value="${entry.workingLoad ?? ""}" />
      </label>
      <label>
        <span class="field-label">Flat load <span class="units">N per washer</span></span>
        <input class="belleville-flat-load" type="number" step="any" min="0" placeholder="Flat load" value="${entry.flatLoad ?? ""}" />
      </label>
      <label>
        <span class="field-label">Count</span>
        <input class="belleville-count" type="number" step="1" min="1" value="${entry.count ?? 1}" />
      </label>
      <label>
        <span class="field-label">Stack</span>
        <select class="belleville-arrangement">
          <option value="series"${entry.arrangement === "series" ? " selected" : ""}>Series</option>
          <option value="parallel"${entry.arrangement === "parallel" ? " selected" : ""}>Parallel</option>
        </select>
      </label>
      <button type="button" class="secondary-button belleville-remove">Remove</button>
    `;

    row.querySelector(".belleville-remove").addEventListener("click", () => {
      row.remove();
      recalculate();
    });

    return row;
  }

  function renderBellevilleRows(washers) {
    if (!bellevilleRowsEl) return;
    bellevilleRowsEl.innerHTML = "";

    const entries = Array.isArray(washers) ? washers : [];
    for (const entry of entries) {
      bellevilleRowsEl.appendChild(createBellevilleRow(entry));
    }
  }

  function readInputs() {
    const values = {};
    for (const field of numberFields) {
      values[field] = Number(document.getElementById(field).value);
    }
    for (const field of materialSelectIds) {
      values[field] = document.getElementById(field).value;
    }
    values.frictionFlange = document.getElementById("frictionFlange").value;
    values.frictionBolt = document.getElementById("frictionBolt").value;
    values.frictionNut = document.getElementById("frictionNut").value;
    for (const field of optionalNumberFields) {
      values[field] = readOptionalNumber(field);
    }
    values.boltType = boltTypeEl && boltTypeEl.value === "bnut" ? "bnut" : "bolt";
    values.washerType = washerTypeEl ? washerTypeEl.value : "custom";
    values.bellevilleWashers = readBellevilleWashers();
    return values;
  }

  function readState() {
    return {
      ...readMetadata(),
      inputs: readInputs(),
    };
  }

  function currentCaseName() {
    return deriveCaseName(documentIdEl.value, titleEl.value);
  }

  function updateDerivedCaseName() {
    if (derivedCaseNameEl) {
      const name = currentCaseName();
      derivedCaseNameEl.textContent = name || "—";
    }
  }

  function updatePageTitle() {
    const docId = documentIdEl.value.trim();
    const appName = "Bolt Stress Calculator";
    document.title = docId ? `${docId} — ${appName}` : appName;
  }

  function setMetadata(metadata) {
    documentIdEl.value = metadata.documentId || "";
    titleEl.value = metadata.title || "";
    updatePageTitle();
    updateDerivedCaseName();
  }

  function setInputValues(values) {
    const data = getData();
    const listMaterialNames = getMaterialsApi().listMaterialNames || (() => data.MATERIAL_NAMES || []);
    const materialOptions = listMaterialNames(true);
    const frictionOptions = data.FRICTION_NAMES || [];

    for (const field of numberFields) {
      const input = document.getElementById(field);
      if (input) input.value = values[field];
    }

    for (const field of optionalNumberFields) {
      const input = document.getElementById(field);
      if (input) input.value = values[field] == null || Number.isNaN(values[field]) ? "" : values[field];
    }

    populateSelect("materialBolt", materialOptions, values.materialBolt);
    populateSelect("materialFlange", materialOptions, values.materialFlange);
    populateSelect("materialWasher", materialOptions, values.materialWasher);
    populateSelect("frictionFlange", frictionOptions, values.frictionFlange);
    populateSelect("frictionBolt", frictionOptions, values.frictionBolt);
    populateSelect("frictionNut", frictionOptions, values.frictionNut);
    if (boltTypeEl) {
      boltTypeEl.value = values.boltType === "bnut" ? "bnut" : "bolt";
    }
    updateBoltTypePanels(values.boltType);
    if (washerTypeEl) {
      washerTypeEl.value = values.washerType === "belleville" ? "belleville" : "custom";
    }
    updateWasherModePanels(values.washerType);
    renderBellevilleRows(values.bellevilleWashers || []);
  }

  function applyState(state) {
    setMetadata(state);
    setInputValues(state.inputs || getData().DEFAULT_INPUTS || {});
  }

  function resultRow(label, symbol, value, units = "", formula = "") {
    const format = window.BoltCalcFormat || {};
    const formatIdentifier = format.formatIdentifier || ((text) => text);
    const formatFormula = format.formatFormula || ((text) => text);

    return `
      <tr>
        <td>${label}</td>
        <td class="symbol">${formatIdentifier(symbol)}</td>
        <td class="numeric">${typeof value === "string" ? value : formatNumber(value)}</td>
        <td>${units}</td>
        <td class="formula">${formatFormula(formula)}</td>
      </tr>
    `;
  }

  function renderSummary(result) {
    document.getElementById("summary-title").textContent = `Joint summary μ = ${result.inputs.muThread}`;
    const belleville = result.belleville;
    const showBellevilleSummary =
      result.inputs.washerType === "belleville" && belleville && belleville.stacks.length;
    const bellevilleCards = showBellevilleSummary
      ? `
      <div class="summary-card${belleville.anyFlattened ? " summary-card-warn" : ""}">
        <span class="summary-label">Belleville stack flattened</span>
        <strong>${belleville.anyFlattened ? "Yes" : "No"}</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Belleville max stack load</span>
        <strong>${formatNumber(belleville.maxStackForce, 1)} N</strong>
      </div>
    `
      : "";

    summaryEl.innerHTML = `
      <div class="summary-card">
        <span class="summary-label">Pressure</span>
        <strong>${formatNumber(result.inputs.q, 1)} MPa</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Nominal torque</span>
        <strong>${formatNumber(result.inputs.torque, 1)} N·m</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Axial bolt stress, max preload</span>
        <strong>${formatNumber(result.stresses.preload.axialMax, 2)} MPa</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">v-M bolt stress, max preload</span>
        <strong>${formatNumber(result.stresses.preload.vonMisesMax, 2)} MPa</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Heated bolt stress, nom preload</span>
        <strong>${formatNumber(result.stresses.heated.preloadAxial, 2)} MPa</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Final bolt stress, nom preload</span>
        <strong>${formatNumber(result.stresses.heated.pressurizedAxial, 2)} MPa</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Bolt FOSy, max preload</span>
        <strong>${formatNumber(result.factors.boltYieldPreload, 2)}</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Final flange load, nom preload</span>
        <strong>${formatNumber(result.heated.flangeLoadTotalHeated, 1)} N</strong>
      </div>
      <div class="summary-card">
        <span class="summary-label">Final flange load FOS, nom preload</span>
        <strong>${formatNumber(result.factors.flangeNomPreload, 3)}</strong>
      </div>
      ${bellevilleCards}
    `;
  }

  function renderResults(result) {
    const rows = (result.resultSteps || []).map((step) =>
      resultRow(step.label, step.symbol, step.value, step.units, step.formula)
    );

    resultsBody.innerHTML = rows.join("");
    renderSummary(result);
  }

  function setCaseStatus(message, isError = false) {
    if (!caseStatusEl) return;
    caseStatusEl.textContent = message;
    caseStatusEl.classList.toggle("error-text", isError);
  }

  function refreshCaseSelect(activeCaseId = null) {
    const casesApi = getCasesApi();
    const savedCases = casesApi.listCases ? casesApi.listCases() : [];

    caseSelectEl.innerHTML = "";
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = savedCases.length ? "Load saved case…" : "No saved cases yet";
    caseSelectEl.appendChild(placeholder);

    for (const savedCase of savedCases) {
      const option = document.createElement("option");
      option.value = savedCase.id;
      option.textContent = `${savedCase.caseName} (${new Date(savedCase.savedAt).toLocaleString()})`;
      option.selected = savedCase.id === activeCaseId;
      caseSelectEl.appendChild(option);
    }
  }

  function persistSession() {
    const casesApi = getCasesApi();
    if (!casesApi.saveSession) return;
    const session = casesApi.readSession ? casesApi.readSession() : {};
    casesApi.saveSession({
      ...session,
      ...readState(),
    });
  }

  function recalculate() {
    const calculate = getCalculator().calculate;
    if (!calculate) {
      return;
    }

    try {
      const result = calculate(readInputs());
      renderResults(result);
      persistSession();
    } catch (error) {
      summaryEl.innerHTML = `<div class="error">${error.message}</div>`;
      resultsBody.innerHTML = "";
    }
  }

  function resetDefaults() {
    const data = getData();
    applyState({
      ...(data.DEFAULT_METADATA || {}),
      inputs: data.DEFAULT_INPUTS || {},
    });
    setCaseStatus("Restored default inputs.");
    refreshCaseSelect();
    recalculate();
  }

  function saveCurrentCase() {
    try {
      const casesApi = getCasesApi();
      if (!casesApi.saveCase) {
        throw new Error("Case storage is unavailable in this browser.");
      }
      const savedCase = casesApi.saveCase(currentCaseName(), readState());
      refreshCaseSelect(savedCase.id);
      setCaseStatus(`Saved case "${savedCase.caseName}".`);
    } catch (error) {
      setCaseStatus(error.message, true);
    }
  }

  function loadSelectedCase() {
    const caseId = caseSelectEl.value;
    if (!caseId) return;

    try {
      const casesApi = getCasesApi();
      const savedCase = casesApi.loadCase(caseId);
      applyState(savedCase);
      setCaseStatus(`Loaded case "${savedCase.caseName}".`);
      refreshCaseSelect(savedCase.id);
      recalculate();
    } catch (error) {
      setCaseStatus(error.message, true);
    }
  }

  function deleteSelectedCase() {
    const caseId = caseSelectEl.value;
    if (!caseId) {
      setCaseStatus("Select a saved case to delete.", true);
      return;
    }

    const selectedOption = caseSelectEl.options[caseSelectEl.selectedIndex];
    const casesApi = getCasesApi();
    casesApi.deleteCase(caseId);
    refreshCaseSelect();
    caseSelectEl.value = "";
    setCaseStatus(`Deleted case "${selectedOption.textContent.split(" (")[0]}".`);
  }

  function exportSelectedCase() {
    try {
      const casesApi = getCasesApi();
      const caseId = caseSelectEl.value;

      if (caseId && casesApi.exportCaseById) {
        const savedCase = casesApi.exportCaseById(caseId);
        setCaseStatus(`Exported case "${savedCase.caseName}".`);
        return;
      }

      if (!casesApi.exportCaseSnapshot) {
        throw new Error("Case export is unavailable in this browser.");
      }

      const snapshot = casesApi.exportCaseSnapshot(currentCaseName(), readState());
      setCaseStatus(`Exported case "${snapshot.caseName}".`);
    } catch (error) {
      setCaseStatus(error.message, true);
    }
  }

  function exportAllSavedCases() {
    try {
      const casesApi = getCasesApi();
      if (!casesApi.exportAllCases) {
        throw new Error("Case export is unavailable in this browser.");
      }

      const count = casesApi.exportAllCases();
      setCaseStatus(`Exported ${count} saved case${count === 1 ? "" : "s"}.`);
    } catch (error) {
      setCaseStatus(error.message, true);
    }
  }

  function importCaseFromFile(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const casesApi = getCasesApi();
        if (!casesApi.importCasesFromEnvelope) {
          throw new Error("Case import is unavailable in this browser.");
        }
        const envelope = JSON.parse(reader.result);
        const imported = casesApi.importCasesFromEnvelope(envelope);
        const last = imported[imported.length - 1];
        refreshCaseSelect(last.id);
        if (imported.length === 1) {
          setCaseStatus(`Imported case "${last.caseName}". Select it and click Load to open it.`);
        } else {
          setCaseStatus(`Imported ${imported.length} cases.`);
        }
      } catch (error) {
        setCaseStatus(`Import failed: ${error.message}`, true);
      }
    };
    reader.onerror = () => setCaseStatus("Import failed: could not read file.", true);
    reader.readAsText(file);
  }

  function bindEvents() {
    form.addEventListener("input", recalculate);
    form.addEventListener("change", recalculate);

    documentIdEl.addEventListener("input", () => {
      updatePageTitle();
      updateDerivedCaseName();
      persistSession();
    });
    titleEl.addEventListener("input", () => {
      updateDerivedCaseName();
      persistSession();
    });

    document.getElementById("reset-button").addEventListener("click", resetDefaults);
    document.getElementById("save-case-button").addEventListener("click", saveCurrentCase);
    document.getElementById("load-case-button").addEventListener("click", loadSelectedCase);
    document.getElementById("export-case-button").addEventListener("click", exportSelectedCase);
    document.getElementById("export-all-cases-button").addEventListener("click", exportAllSavedCases);
    document.getElementById("delete-case-button").addEventListener("click", deleteSelectedCase);
    caseSelectEl.addEventListener("change", loadSelectedCase);

    const importButton = document.getElementById("import-case-button");
    const importInput = document.getElementById("import-case-input");
    if (importButton && importInput) {
      importButton.addEventListener("click", () => importInput.click());
      importInput.addEventListener("change", () => {
        importCaseFromFile(importInput.files[0]);
        importInput.value = "";
      });
    }

    if (addBellevilleButton) {
      addBellevilleButton.addEventListener("click", () => {
        bellevilleRowsEl.appendChild(createBellevilleRow());
        recalculate();
      });
    }

    if (boltTypeEl) {
      boltTypeEl.addEventListener("change", () => {
        updateBoltTypePanels(boltTypeEl.value);
        recalculate();
      });
    }

    if (washerTypeEl) {
      washerTypeEl.addEventListener("change", () => {
        updateWasherModePanels(washerTypeEl.value);
        recalculate();
      });
    }
  }

  function bootstrap() {
    bindEvents();

    const data = getData();
    if (!data.DEFAULT_INPUTS || !getCalculator().calculate) {
      summaryEl.innerHTML =
        '<div class="error">Calculator failed to initialize. Open index.html from the bolt-calculator folder so js/bolt-calculator.js can load.</div>';
      return;
    }

    const session = getCasesApi().readSession ? getCasesApi().readSession() : null;
    if (session && session.inputs) {
      applyState(session);
    } else {
      applyState({
        ...data.DEFAULT_METADATA,
        inputs: data.DEFAULT_INPUTS,
      });
    }

    refreshCaseSelect(session && session.activeCaseId);
    recalculate();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrap);
  } else {
    bootstrap();
  }
})();
