/** Material and friction tables used by the calculator. */
const MATERIALS = [
  {
    name: "A-286",
    spec: "ASTM A276",
    yield20: 200,
    ultimate20: null,
    elasticModulus20: 200,
    ctePolyFit: null,
    yield260: null,
    ultimate260: null,
    elasticModulus260GPa: 181.8,
    cte260: null,
  },
  {
    name: "Inconel 718",
    spec: "ASTM A276",
    yield20: null,
    ultimate20: null,
    elasticModulus20: 200,
    ctePolyFit: 13.7e-6,
    yield260: 1123,
    ultimate260: null,
    elasticModulus260GPa: 200,
    cte260: 13.7e-6,
  },
  {
    name: "MP-159",
    spec: "Plansee",
    yield20: 1723,
    ultimate20: null,
    elasticModulus20: 243,
    ctePolyFit: 1.746e-5,
    yield260: 1654.08,
    ultimate260: null,
    elasticModulus260GPa: 224,
    cte260: null,
  },
  {
    name: "316 SST",
    spec: "ASTM A276",
    yield20: 205,
    ultimate20: 515,
    elasticModulus20: 200,
    ctePolyFit: 1.314e-5,
    yield260: 129.15,
    ultimate260: 360.5,
    elasticModulus260GPa: 184,
    cte260: 1.746e-5,
  },
  {
    name: "Gr 12.9 Steel",
    spec: "ISO 898",
    yield20: 1100,
    ultimate20: 1220,
    elasticModulus20: 200,
    ctePolyFit: 2.5,
    yield260: 913,
    ultimate260: 1146.8,
    elasticModulus260GPa: 186,
    cte260: 1.314e-5,
  },
  {
    name: "Ti 6Al-4V",
    spec: "MIL-T-9047",
    yield20: 827.3712,
    ultimate20: 896.3188,
    elasticModulus20: 116.521444,
    ctePolyFit: null,
    yield260: 537.79128,
    ultimate260: 654.312724,
    elasticModulus260GPa: 99.0432274,
    cte260: 9.3e-6,
  },
  {
    name: "Mo 361 22mm",
    spec: "ASTM B387",
    yield20: 515,
    ultimate20: 620,
    elasticModulus20: 330,
    ctePolyFit: 4.5e-6,
    yield260: null,
    ultimate260: null,
    elasticModulus260GPa: 310,
    cte260: 4.5e-6,
  },
  {
    name: "Mo 361 25mm",
    spec: "ASTM B387",
    yield20: 497,
    ultimate20: 497,
    elasticModulus20: 330,
    ctePolyFit: null,
    yield260: 369,
    ultimate260: 389,
    elasticModulus260GPa: 310,
    cte260: 4.5e-6,
  },
  {
    name: "TZM",
    spec: "ASTM B387",
    yield20: null,
    ultimate20: null,
    elasticModulus20: null,
    ctePolyFit: null,
    yield260: null,
    ultimate260: null,
    elasticModulus260GPa: null,
    cte260: null,
  },
];

const FRICTION_SURFACES = [
  { name: "NiPTFE", material1: "NiPTFE", material2: "NiPTFE", roughness1: 1.6, roughness2: 1.6, mu: 0.2 },
  { name: "Molybdenum", material1: "Molybdenum", material2: "Molybdenum", roughness1: 0.8, roughness2: 0.8, mu: 0.2 },
  { name: "Stainless Steel", material1: "Stainless Steel", material2: "Stainless Steel", roughness1: 0.8, roughness2: 0.8, mu: 0.2 },
];

const DEFAULT_METADATA = {
  documentId: "",
  title: "Bolted joint analysis",
};

const MATERIAL_NAMES = MATERIALS.map((entry) => entry.name);
const FRICTION_NAMES = FRICTION_SURFACES.map((entry) => entry.name);

const DEFAULT_INPUTS = {
  q: 140,
  odPi: 10.5,
  dFod: 14.14,
  dFid: 3.8,
  poisson: 0.3,
  tInitial: 20,
  tFinal: 260,
  materialBolt: "Ti 6Al-4V",
  materialFlange: "Mo 361 22mm",
  materialWasher: "Mo 361 25mm",
  frictionFlange: "NiPTFE",
  frictionBolt: "NiPTFE",
  frictionNut: "Stainless Steel",
  lWasher: 0.1,
  lFlange: 33,
  nBolts: 1,
  boltType: "bolt",
  bnutOd: null,
  dThd: 16,
  pThd: 1.5,
  beta: 30,
  dHead: 13,
  muThread: 0.2,
  muHead: 0.2,
  torque: 105,
  torqueUncertainty: 10,
  lHousingThread: 23,
  customTensileArea: null,
  washerType: "custom",
  customWasherOd: null,
  customWasherId: null,
  customWasherThickness: null,
  bellevilleWashers: [],
};

window.BoltCalcData = {
  MATERIALS,
  FRICTION_SURFACES,
  MATERIAL_NAMES,
  FRICTION_NAMES,
  DEFAULT_METADATA,
  DEFAULT_INPUTS,
};


const PROPERTY_ALIASES = {
  "elastic modulus": "elasticModulus",
  "yield strength": "yield",
  "ultimate strength": "ultimate",
  cte: "cte",
};

function getMaterialsTable() {
  return window.BoltCalcData && window.BoltCalcData.MATERIALS;
}

function lerp(t, t0, v0, t1, v1) {
  if (v0 == null && v1 == null) return null;
  if (v0 == null) return v1;
  if (v1 == null) return v0;
  if (t <= t0) return v0;
  if (t >= t1) return v1;
  const ratio = (t - t0) / (t1 - t0);
  return v0 + ratio * (v1 - v0);
}

function getMaterial(name) {
  const materials = getMaterialsTable() || [];
  const material = materials.find((entry) => entry.name === name);
  if (!material) {
    throw new Error(`Unknown material: ${name}`);
  }
  return material;
}

function getMaterialProperty(materialName, propertyName, temperatureC) {
  const material = getMaterial(materialName);
  const property = PROPERTY_ALIASES[propertyName.toLowerCase()];
  if (!property) {
    throw new Error(`Unknown material property: ${propertyName}`);
  }

  if (property === "elasticModulus") {
    // Modulus is tabulated in GPa; convert to MPa so downstream stiffness
    // (k = E·A/L) comes out in N/mm.
    const toMPa = (gpa) => (gpa == null ? null : gpa * 1000);
    const at20 = toMPa(material.elasticModulus20);
    const at260 = toMPa(material.elasticModulus260GPa);
    return lerp(temperatureC, 20, at20, 260, at260);
  }

  if (property === "yield") {
    return lerp(temperatureC, 20, material.yield20, 260, material.yield260);
  }

  if (property === "ultimate") {
    return lerp(temperatureC, 20, material.ultimate20, 260, material.ultimate260);
  }

  if (property === "cte") {
    const at20 = material.ctePolyFit ?? material.cte260;
    const at260 = material.cte260 ?? material.ctePolyFit;
    return lerp(temperatureC, 20, at20, 260, at260);
  }

  return null;
}

function listMaterialNames(includeIncomplete = false) {
  const materials = getMaterialsTable() || [];
  if (includeIncomplete) {
    return materials.map((entry) => entry.name);
  }
  return materials.filter((entry) => entry.yield20 != null || entry.yield260 != null).map((entry) => entry.name);
}

window.BoltCalcMaterials = {
  getMaterialProperty,
  listMaterialNames,
};


function getMaterialPropertyFromApi(materialName, propertyName, temperatureC) {
  const api = window.BoltCalcMaterials;
  if (!api || !api.getMaterialProperty) {
    throw new Error("Material lookup failed to initialize.");
  }
  return api.getMaterialProperty(materialName, propertyName, temperatureC);
}

const PI = Math.PI;
const DEG = PI / 180;

function washerArea(nBolts, dFod, dFid) {
  return nBolts * (PI / 4) * (dFod ** 2 - dFid ** 2);
}

function seriesStiffness(stiffnesses) {
  const valid = stiffnesses.filter((value) => value != null && value > 0 && Number.isFinite(value));
  if (!valid.length) return null;
  if (valid.length === 1) return valid[0];
  return 1 / valid.reduce((sum, stiffness) => sum + 1 / stiffness, 0);
}

function parseOptionalPositive(value) {
  const parsed = Number(value);
  if (!parsed || parsed <= 0 || Number.isNaN(parsed)) return null;
  return parsed;
}

function bellevilleStackSpringRate(entry) {
  const springRate = parseOptionalPositive(entry.springRate);
  const count = Math.max(1, Math.floor(Number(entry.count) || 1));
  if (!springRate) return null;
  if (entry.arrangement === "parallel") return springRate * count;
  return springRate / count;
}

function bellevilleStackFlatCapacity(entry) {
  const flatLoad = parseOptionalPositive(entry.flatLoad);
  const count = Math.max(1, Math.floor(Number(entry.count) || 1));
  if (!flatLoad) return null;
  if (entry.arrangement === "parallel") return flatLoad * count;
  return flatLoad;
}

function minBellevilleCountWithoutFlattening(entry, maxStackForce) {
  const flatLoad = parseOptionalPositive(entry.flatLoad);
  if (!flatLoad || !maxStackForce || maxStackForce <= 0) {
    return { minCount: null, note: "Enter flat load to evaluate stack sizing" };
  }

  if (entry.arrangement === "parallel") {
    const minCount = Math.ceil(maxStackForce / flatLoad);
    return {
      minCount,
      note: minCount <= Math.max(1, Number(entry.count) || 1) ? "OK at current count" : "increase parallel count",
    };
  }

  if (maxStackForce <= flatLoad) {
    return { minCount: Math.max(1, Math.floor(Number(entry.count) || 1)), note: "OK in series at current count" };
  }

  return {
    minCount: Math.ceil(maxStackForce / flatLoad),
    note: "series stack sees full load; use parallel nesting or higher flat-load washer",
  };
}

function analyzeBellevilleStacks(bellevilleWashers, maxStackForce) {
  if (!Array.isArray(bellevilleWashers) || !bellevilleWashers.length) {
    return {
      stacks: [],
      effectiveStiffness: null,
      anyFlattened: false,
      maxStackForce,
    };
  }

  const stacks = bellevilleWashers.map((entry, index) => {
    const springRate = parseOptionalPositive(entry.springRate);
    const workingLoad = parseOptionalPositive(entry.workingLoad);
    const flatLoad = parseOptionalPositive(entry.flatLoad);
    const count = Math.max(1, Math.floor(Number(entry.count) || 1));
    const arrangement = entry.arrangement === "parallel" ? "parallel" : "series";
    const stackRate = springRate ? bellevilleStackSpringRate({ ...entry, springRate, count, arrangement }) : null;
    const flatCapacity = flatLoad ? bellevilleStackFlatCapacity({ ...entry, flatLoad, count, arrangement }) : null;
    const flattened = flatCapacity != null && maxStackForce >= flatCapacity;
    const effectiveRate = flattened || !stackRate ? null : stackRate;
    const sizing = minBellevilleCountWithoutFlattening({ ...entry, flatLoad, count, arrangement }, maxStackForce);

    return {
      index: index + 1,
      springRate,
      workingLoad,
      flatLoad,
      count,
      arrangement,
      stackRate,
      flatCapacity,
      flattened,
      effectiveRate,
      minCount: sizing.minCount,
      minCountNote: sizing.note,
      loadRatio:
        flatCapacity != null && flatCapacity > 0 ? maxStackForce / flatCapacity : null,
    };
  });

  return {
    stacks,
    effectiveStiffness: seriesStiffness(stacks.map((stack) => stack.effectiveRate).filter(Boolean)),
    anyFlattened: stacks.some((stack) => stack.flattened),
    maxStackForce,
  };
}

function bellevilleStackStiffness(entry) {
  return bellevilleStackSpringRate(entry);
}

function resolveBellevilleStiffness(bellevilleWashers, bellevilleAnalysis) {
  if (bellevilleAnalysis) return bellevilleAnalysis.effectiveStiffness;
  if (!Array.isArray(bellevilleWashers) || !bellevilleWashers.length) return null;
  const stackRates = bellevilleWashers.map(bellevilleStackStiffness).filter(Boolean);
  return seriesStiffness(stackRates);
}

function resolveCustomWasherGeometry(inputs) {
  const od = inputs.customWasherOd ?? inputs.dFod;
  const id = inputs.customWasherId ?? inputs.dFid;
  const thickness = inputs.customWasherThickness ?? inputs.lWasher;

  return {
    od,
    id,
    thickness,
    area: washerArea(inputs.nBolts, od, id),
  };
}

function effectiveWasherLength(inputs) {
  if (inputs.washerType === "belleville") {
    return inputs.lWasher;
  }
  return resolveCustomWasherGeometry(inputs).thickness;
}

function isBellevilleWasherMode(inputs) {
  return inputs.washerType === "belleville";
}

function customWasherStiffness(materialProps, customWasher) {
  if (!customWasher.thickness || customWasher.thickness <= 0) return null;
  return (materialProps.eWasher * customWasher.area) / customWasher.thickness;
}

function resolveWasherStiffness(inputs, materialProps, bellevilleAnalysis) {
  const belleville = bellevilleAnalysis || analyzeBellevilleStacks(inputs.bellevilleWashers || [], 0);

  if (isBellevilleWasherMode(inputs)) {
    const kBelleville = resolveBellevilleStiffness(inputs.bellevilleWashers, belleville) ?? 0;
    return {
      washerType: "belleville",
      customWasher: null,
      kFlat: 0,
      kBelleville,
      kWasher: kBelleville,
      belleville,
    };
  }

  const customWasher = resolveCustomWasherGeometry(inputs);
  const kFlat = customWasherStiffness(materialProps, customWasher) ?? 0;

  return {
    washerType: "custom",
    customWasher,
    kFlat,
    kBelleville: 0,
    kWasher: kFlat,
    belleville,
  };
}

function standardBoltTensileArea(dThd, pThd) {
  return 0.7854 * (dThd - 0.9743 * pThd) ** 2;
}

function bnutTensileArea(bnutOd, dThd) {
  return (PI / 4) * (bnutOd ** 2 - dThd ** 2);
}

function resolveTensileArea(inputs) {
  const isBnut = inputs.boltType === "bnut";
  const bnutOd = inputs.bnutOd;
  // A B-nut carries load in the annular wall between its outer diameter and the
  // thread major diameter (used as the bore/ID). Fall back to the solid-thread
  // area if the B-nut OD is missing or not larger than the thread diameter.
  const bnutValid = isBnut && bnutOd != null && !Number.isNaN(bnutOd) && bnutOd > inputs.dThd;
  const standard = bnutValid
    ? bnutTensileArea(bnutOd, inputs.dThd)
    : standardBoltTensileArea(inputs.dThd, inputs.pThd);
  const standardFormula = bnutValid
    ? "π/4×(Db,OD²−Dthd²)"
    : "0.7854×(Dthd−0.9743×Pthd)²";
  const custom = inputs.customTensileArea;

  if (custom != null && !Number.isNaN(custom) && custom > 0) {
    return {
      value: custom,
      standard,
      standardFormula,
      source: "custom",
      formula: "At (user specified)",
    };
  }

  return {
    value: standard,
    standard,
    standardFormula,
    source: bnutValid ? "bnut" : "standard",
    formula: standardFormula,
  };
}

function torqueCoefficient(pThd, muThread, d2, betaDeg, muHead, dHead) {
  return pThd / (2 * PI) + (muThread * d2) / 2 / Math.cos(betaDeg * DEG) + (muHead * dHead) / 2;
}

function boltShearStress(torque, preload, dHead, muThread, dThd, tensileArea) {
  const effectiveTorque = torque - preload * (dHead * 1e-3) / 2 * muThread;
  return effectiveTorque * 1e3 * (dThd / 2) / (tensileArea ** 2 / (2 * PI));
}

function vonMises(axial, shear) {
  return Math.sqrt(axial ** 2 + 3 * shear ** 2);
}

function preloadFromTorque(torque, xMm) {
  return torque / (xMm * 1e-3);
}

function thermalBlock(inputs, materialProps, tensileArea, kWasher) {
  const lWasher = effectiveWasherLength(inputs);
  const lBolt = inputs.lFlange + lWasher;
  const deltaT = inputs.tFinal - inputs.tInitial;
  const deltaLength =
    (materialProps.cteBolt * lBolt - materialProps.cteFlange * inputs.lFlange - materialProps.cteWasher * lWasher) *
    deltaT;
  const thermalStrain = deltaLength / lBolt;
  const kBolt = (materialProps.eBolt * tensileArea) / lBolt;
  const kThermal = kWasher > 0 ? (kBolt * kWasher) / (kBolt + kWasher) : kBolt;
  const deltaPreloadForce = kThermal * deltaLength;
  const stressReduction = deltaPreloadForce / tensileArea;
  const stressReductionRigid = materialProps.eBolt * thermalStrain;

  return {
    lBolt,
    deltaT,
    deltaLength,
    thermalStrain,
    kBolt,
    kWasher,
    kThermal,
    deltaPreloadForce,
    stressReduction,
    stressReductionRigid,
  };
}

function jointStiffness(inputs, materialProps, tensileArea, flangeAreaValue, bellevilleAnalysis) {
  const lWasher = effectiveWasherLength(inputs);
  const lBolt = inputs.lFlange + lWasher;
  const kBolt = (materialProps.eBolt * tensileArea) / lBolt;
  const washerStiffness = resolveWasherStiffness(inputs, materialProps, bellevilleAnalysis);
  const { kFlat, kBelleville, kWasher, customWasher, washerType } = washerStiffness;
  const kBoltEffectiveInd = kWasher > 0 ? (kBolt * kWasher) / (kBolt + kWasher) : kBolt;
  const kBoltEffective = inputs.nBolts * kBoltEffectiveInd;
  const kFlange = (materialProps.eFlange * flangeAreaValue) / inputs.lFlange;
  const cBolt = kBoltEffective / (kBoltEffective + kFlange);
  const cFlange = 1 - cBolt;

  return {
    lBolt,
    lWasher,
    washerType,
    customWasher,
    kBolt,
    kFlat,
    kBelleville,
    kWasher,
    kBoltEffectiveInd,
    kBoltEffective,
    kFlange,
    cBolt,
    cFlange,
    belleville: washerStiffness.belleville,
  };
}

function pressurizedLoads(preloadInd, cBolt, cFlange, axialLoadInd) {
  const boltLoadInd = preloadInd + cBolt * axialLoadInd;
  const flangeLoadInd = preloadInd - cFlange * axialLoadInd;
  return { boltLoadInd, flangeLoadInd };
}

function heatedLoads(roomTemp, stressReduction, tensileArea, cFlange, nBolts) {
  const deltaPreload = stressReduction * tensileArea;
  const boltLoadIndHeated = roomTemp.boltLoadInd - deltaPreload;
  const boltLoadTotalHeated = boltLoadIndHeated * nBolts;
  const flangeLoadTotalHeated = roomTemp.flangeLoadTotal - cFlange * deltaPreload * nBolts;
  const boltStressHeated = boltLoadIndHeated / tensileArea;
  const boltStressPreloadHeated = roomTemp.preloadStress - stressReduction;

  return {
    deltaPreload,
    boltLoadIndHeated,
    boltLoadIndHeatedMin: roomTemp.boltLoadIndMin - deltaPreload,
    boltLoadTotalHeated,
    boltLoadTotalHeatedMin: roomTemp.boltLoadIndMin * nBolts - deltaPreload * nBolts,
    flangeLoadTotalHeated,
    flangeLoadTotalHeatedMin: roomTemp.flangeLoadTotalMin - cFlange * deltaPreload * nBolts,
    boltStressHeated,
    boltStressPreloadHeated,
  };
}

function assignRoomTempTotals(roomTemp, roomTempMin, nBolts) {
  roomTemp.boltLoadTotal = roomTemp.boltLoadInd * nBolts;
  roomTemp.flangeLoadTotal = roomTemp.flangeLoadInd * nBolts;
  roomTempMin.boltLoadIndMin = roomTempMin.boltLoadInd;
  roomTempMin.boltLoadTotalMin = roomTempMin.boltLoadInd * nBolts;
  roomTempMin.flangeLoadTotalMin = roomTempMin.flangeLoadInd * nBolts;
}

function evaluateAtTorque(inputs, materialProps, geometry, torque) {
  const preloadInd = preloadFromTorque(torque, geometry.xMm);
  const preloadStress = preloadInd / geometry.tensileArea;
  const shearStress = boltShearStress(
    torque,
    preloadInd,
    inputs.dHead,
    inputs.muThread,
    inputs.dThd,
    geometry.tensileArea
  );

  return {
    torque,
    preloadInd,
    preloadStress,
    shearStress,
    vonMisesStress: vonMises(preloadStress, shearStress),
  };
}

function lookupMaterialProperty(materialName, propertyName, temperatureC) {
  try {
    return getMaterialPropertyFromApi(materialName, propertyName, temperatureC);
  } catch (_error) {
    return null;
  }
}

function lookupComponentProperties(materialName, tFinal) {
  return {
    name: materialName,
    elasticModulus20: lookupMaterialProperty(materialName, "elastic modulus", 20),
    elasticModulusFinal: lookupMaterialProperty(materialName, "elastic modulus", tFinal),
    yield20: lookupMaterialProperty(materialName, "yield strength", 20),
    yield260: lookupMaterialProperty(materialName, "yield strength", 260),
    yieldFinal: lookupMaterialProperty(materialName, "yield strength", tFinal),
    ultimate20: lookupMaterialProperty(materialName, "ultimate strength", 20),
    ultimateFinal: lookupMaterialProperty(materialName, "ultimate strength", tFinal),
    cte20: lookupMaterialProperty(materialName, "cte", 20),
    cte260: lookupMaterialProperty(materialName, "cte", 260),
    cteFinal: lookupMaterialProperty(materialName, "cte", tFinal),
  };
}

function buildMaterialProps(inputs) {
  const bolt = lookupComponentProperties(inputs.materialBolt, inputs.tFinal);
  const flange = lookupComponentProperties(inputs.materialFlange, inputs.tFinal);
  const washer = lookupComponentProperties(inputs.materialWasher, inputs.tFinal);

  return {
    bolt,
    flange,
    washer,
    eBolt: bolt.elasticModulusFinal,
    eFlange: flange.elasticModulusFinal,
    eWasher: washer.elasticModulusFinal,
    cteBolt: bolt.cteFinal,
    cteFlange: flange.cteFinal,
    cteWasher: washer.cteFinal,
    yield20: bolt.yield20,
    ultimate20: bolt.ultimate20,
    yield260: bolt.yield260,
  };
}

function buildMaterialLookupSteps(inputs, materialProps) {
  const tf = inputs.tFinal;

  function strengthRows(role, symbolRoot, component) {
    return [
      {
        label: `${role} yield strength at 20°C`,
        symbol: `Sy,${symbolRoot},20`,
        value: component.yield20,
        units: "MPa",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.yield20 == null,
      },
      {
        label: `${role} yield strength at 260°C`,
        symbol: `Sy,${symbolRoot},260`,
        value: component.yield260,
        units: "MPa",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.yield260 == null,
      },
      {
        label: `${role} yield strength at ${tf}°C`,
        symbol: `Sy,${symbolRoot},Tf`,
        value: component.yieldFinal,
        units: "MPa",
        formula: `⟦${component.name}⟧ @ Tf`,
        hidden: component.yieldFinal == null || tf === 20 || tf === 260,
      },
      {
        label: `${role} ultimate strength at 20°C`,
        symbol: `Su,${symbolRoot},20`,
        value: component.ultimate20,
        units: "MPa",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.ultimate20 == null,
      },
      {
        label: `${role} ultimate strength at ${tf}°C`,
        symbol: `Su,${symbolRoot},Tf`,
        value: component.ultimateFinal,
        units: "MPa",
        formula: `⟦${component.name}⟧ @ Tf`,
        hidden: component.ultimateFinal == null || tf === 20 || tf === 260,
      },
    ];
  }

  function componentRows(role, symbolRoot, component) {
    return [
      {
        label: `${role} elastic modulus at 20°C`,
        symbol: `E${symbolRoot},20`,
        value: component.elasticModulus20 == null ? null : component.elasticModulus20 / 1000,
        units: "GPa",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.elasticModulus20 == null,
      },
      {
        label: `${role} elastic modulus at ${tf}°C`,
        symbol: `E${symbolRoot},Tf`,
        value: component.elasticModulusFinal == null ? null : component.elasticModulusFinal / 1000,
        units: "GPa",
        formula: `⟦${component.name}⟧ @ Tf`,
        hidden: component.elasticModulusFinal == null,
      },
      {
        label: `${role} CTE at 20°C`,
        symbol: `CTE${symbolRoot},20`,
        value: component.cte20,
        units: "1/°C",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.cte20 == null,
      },
      {
        label: `${role} CTE at 260°C`,
        symbol: `CTE${symbolRoot},260`,
        value: component.cte260,
        units: "1/°C",
        formula: `⟦${component.name}⟧ table`,
        hidden: component.cte260 == null,
      },
      {
        label: `${role} CTE at ${tf}°C`,
        symbol: `CTE${symbolRoot},Tf`,
        value: component.cteFinal,
        units: "1/°C",
        formula: `⟦${component.name}⟧ @ Tf`,
        hidden: component.cteFinal == null || tf === 20 || tf === 260,
      },
      ...strengthRows(role, symbolRoot, component),
    ];
  }

  return [
    ...componentRows("Bolt", "bolt", materialProps.bolt),
    ...componentRows("Flange", "c", materialProps.flange),
    ...componentRows("Washer", "washer", materialProps.washer),
  ];
}

function maxBellevilleStackForce(values) {
  const valid = values.filter((value) => value != null && Number.isFinite(value) && value > 0);
  if (!valid.length) return 0;
  return Math.max(...valid);
}

function buildBellevilleResultSteps(bellevilleAnalysis) {
  if (!bellevilleAnalysis || !bellevilleAnalysis.stacks.length) return [];

  const steps = [
    {
      label: "Belleville stack load, maximum",
      symbol: "Fb,v,max",
      value: bellevilleAnalysis.maxStackForce,
      units: "N",
      formula: "max(Fb,ind,i,Fb,ind,Fb,ind,th)",
    },
    {
      label: "Belleville stack flattened",
      symbol: "flat,bv",
      value: bellevilleAnalysis.anyFlattened ? "Yes" : "No",
      units: "—",
      formula: "Fb,v,max≥Fflat,cap",
    },
  ];

  for (const stack of bellevilleAnalysis.stacks) {
    if (stack.flatCapacity != null) {
      steps.push({
        label: `Belleville stack ${stack.index} flat capacity`,
        symbol: "Fflat,cap",
        value: stack.flatCapacity,
        units: "N",
        formula: stack.arrangement === "parallel" ? "Fflat×count" : "Fflat",
      });
    }
    if (stack.workingLoad != null) {
      steps.push({
        label: `Belleville stack ${stack.index} working load`,
        symbol: "Fwork",
        value: stack.workingLoad,
        units: "N",
        formula: "catalog working load per washer",
      });
    }
    if (stack.minCount != null) {
      steps.push({
        label: `Belleville stack ${stack.index} min count, no flatten`,
        symbol: "Nmin,bv",
        value: stack.minCount,
        units: "—",
        formula: stack.minCountNote,
      });
    }
    if (stack.loadRatio != null) {
      steps.push({
        label: `Belleville stack ${stack.index} load ratio`,
        symbol: "Fb,v/Fflat",
        value: stack.loadRatio,
        units: "—",
        formula: "Fb,v,max/Fflat,cap",
      });
    }
  }

  return steps;
}

function calculate(inputs) {
  const h = 0.5 * Math.sqrt(3) * inputs.pThd;
  const d2 = (inputs.dThd / 2 - (5 * h) / 8 + h / 4) * 2;
  const xMm = torqueCoefficient(inputs.pThd, inputs.muThread, d2, inputs.beta, inputs.muHead, inputs.dHead);
  const kFactor = xMm / inputs.dThd;
  const axialArea = (PI * inputs.odPi ** 2) / 4;
  const axialLoad = axialArea * inputs.q;
  const axialLoadInd = axialLoad / inputs.nBolts;
  const tensileAreaInfo = resolveTensileArea(inputs);
  const tensileArea = tensileAreaInfo.value;
  const flangeAreaValue = washerArea(inputs.nBolts, inputs.dFod, inputs.dFid);
  const torqueHigh = inputs.torque * (1 + 0.01 * inputs.torqueUncertainty);
  const torqueLow = inputs.torque * (1 - 0.01 * inputs.torqueUncertainty);

  const materialProps = buildMaterialProps(inputs);

  const nominal = evaluateAtTorque(inputs, materialProps, { xMm, tensileArea }, inputs.torque);
  const high = evaluateAtTorque(inputs, materialProps, { xMm, tensileArea }, torqueHigh);
  const low = evaluateAtTorque(inputs, materialProps, { xMm, tensileArea }, torqueLow);

  let bellevilleAnalysis = analyzeBellevilleStacks(inputs.bellevilleWashers || [], high.preloadInd);
  let stiffness = jointStiffness(inputs, materialProps, tensileArea, flangeAreaValue, bellevilleAnalysis);
  let roomTemp = pressurizedLoads(nominal.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
  let roomTempMin = pressurizedLoads(low.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
  let roomTempMax = pressurizedLoads(high.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
  roomTemp.preloadStress = nominal.preloadStress;
  assignRoomTempTotals(roomTemp, roomTempMin, inputs.nBolts);
  let thermal = thermalBlock(inputs, materialProps, tensileArea, stiffness.kWasher);
  let heated = heatedLoads(roomTemp, thermal.stressReduction, tensileArea, stiffness.cFlange, inputs.nBolts);
  let heatedMin = heatedLoads(roomTempMin, thermal.stressReduction, tensileArea, stiffness.cFlange, inputs.nBolts);

  for (let iteration = 0; iteration < 4; iteration += 1) {
    const maxStackForce = maxBellevilleStackForce([
      nominal.preloadInd,
      high.preloadInd,
      roomTemp.boltLoadInd,
      roomTempMax.boltLoadInd,
      heated.boltLoadIndHeated,
    ]);

    if (Math.abs(maxStackForce - bellevilleAnalysis.maxStackForce) < 1) {
      break;
    }

    bellevilleAnalysis = analyzeBellevilleStacks(inputs.bellevilleWashers || [], maxStackForce);
    stiffness = jointStiffness(inputs, materialProps, tensileArea, flangeAreaValue, bellevilleAnalysis);
    roomTemp = pressurizedLoads(nominal.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
    roomTempMin = pressurizedLoads(low.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
    roomTempMax = pressurizedLoads(high.preloadInd, stiffness.cBolt, stiffness.cFlange, axialLoadInd);
    roomTemp.preloadStress = nominal.preloadStress;
    assignRoomTempTotals(roomTemp, roomTempMin, inputs.nBolts);
    thermal = thermalBlock(inputs, materialProps, tensileArea, stiffness.kWasher);
    heated = heatedLoads(roomTemp, thermal.stressReduction, tensileArea, stiffness.cFlange, inputs.nBolts);
    heatedMin = heatedLoads(roomTempMin, thermal.stressReduction, tensileArea, stiffness.cFlange, inputs.nBolts);
  }

  const aplBoltThread = 0.0736081941961171 * 25.4;
  const aplHousingThread = 0.104114710336596 * 25.4;
  const shearAreaBolt = aplBoltThread * inputs.lHousingThread;
  const shearAreaHousing = aplHousingThread * inputs.lHousingThread;

  const flangeFosMin =
    heatedMin.flangeLoadTotalHeatedMin / (heatedMin.flangeLoadTotalHeatedMin + axialLoad);
  const flangeFosNom = heated.flangeLoadTotalHeated / (heated.flangeLoadTotalHeated + axialLoad);

  const threadShear = {
    lHousingThread: inputs.lHousingThread,
    aplBoltThread,
    aplHousingThread,
    shearAreaBolt,
    shearAreaHousing,
    boltPreload: roomTemp.boltLoadInd / shearAreaBolt,
    housingPreload: roomTemp.boltLoadInd / shearAreaHousing,
    boltHeated: heated.boltLoadIndHeated / shearAreaBolt,
    housingHeated: heated.boltLoadIndHeated / shearAreaHousing,
  };

  const resultSteps = [
    ...buildMaterialLookupSteps(inputs, materialProps),
    { label: "Groove OD", symbol: "ODPI", value: inputs.odPi, units: "mm", formula: "input" },
    { label: "Axial pressure area", symbol: "Aq", value: axialArea, units: "mm²", formula: "π×ODPI²/4" },
    { label: "Axial applied load", symbol: "Fa", value: axialLoad, units: "N", formula: "Aq×q" },
    { label: "Torque-to-preload coefficient", symbol: "K", value: kFactor, units: "—", formula: "X/Dthd" },
    { label: "Torque coefficient", symbol: "X", value: xMm, units: "mm", formula: "Pthd/(2π)+μt×d2/2/cos(β)+μn×dhead/2" },
    { label: "Bolt preload, individual", symbol: "Fb,ind,i", value: nominal.preloadInd, units: "N", formula: "T/(X×10⁻³)" },
    { label: "Bolt preload, total", symbol: "Fb", value: nominal.preloadInd * inputs.nBolts, units: "N", formula: "Fb,ind,i×Nbolts" },
    {
      label: "Bolt tensile area",
      symbol: "At",
      value: tensileArea,
      units: "mm²",
      formula: tensileAreaInfo.formula,
    },
    {
      label: "Bolt tensile area (standard)",
      symbol: "At,std",
      value: tensileAreaInfo.standard,
      units: "mm²",
      formula: tensileAreaInfo.standardFormula,
      hidden: tensileAreaInfo.source !== "custom",
    },
    { label: "Bolt tensile stress, preload", symbol: "σt,pre", value: nominal.preloadStress, units: "MPa", formula: "Fb,ind,i/At" },
    {
      label: "Bolt shear stress, preload",
      symbol: "σs,pre",
      value: nominal.shearStress,
      units: "MPa",
      formula: "(T−Fb,ind,i×dhead×10⁻³/2×μt)×10³×Dthd/2/(At²/(2π))",
    },
    { label: "Bolt von Mises stress, preload", symbol: "σvm,pre", value: nominal.vonMisesStress, units: "MPa", formula: "√(σt,pre²+3×σs,pre²)" },
    { label: "Bolt length (clamped)", symbol: "Lbolt", value: stiffness.lBolt, units: "mm", formula: "Lc+Lwasher" },
    { label: "Bolt stiffness", symbol: "kb", value: stiffness.kBolt, units: "N/mm", formula: "Ebolt×At/Lbolt" },
    {
      label: "Flange contact area",
      symbol: "Ac",
      value: flangeAreaValue,
      units: "mm²",
      formula: "Nbolts×π/4×(Df,OD²−Df,ID²)",
    },
    {
      label: "Custom washer OD",
      symbol: "Dw,OD",
      value: stiffness.customWasher?.od,
      units: "mm",
      formula: "input",
      hidden: stiffness.washerType !== "custom",
    },
    {
      label: "Custom washer ID",
      symbol: "Dw,ID",
      value: stiffness.customWasher?.id,
      units: "mm",
      formula: "input",
      hidden: stiffness.washerType !== "custom",
    },
    {
      label: "Custom washer thickness",
      symbol: "Lw,custom",
      value: stiffness.customWasher?.thickness,
      units: "mm",
      formula: "input",
      hidden: stiffness.washerType !== "custom",
    },
    {
      label: "Custom washer area",
      symbol: "Aw,custom",
      value: stiffness.customWasher?.area,
      units: "mm²",
      formula: "Nbolts×π/4×(Dw,OD²−Dw,ID²)",
      hidden: stiffness.washerType !== "custom",
    },
    {
      label: "Custom washer stiffness",
      symbol: "kw,custom",
      value: stiffness.kFlat,
      units: "N/mm",
      formula: "Ewasher×Aw,custom/Lw,custom",
      hidden: stiffness.washerType !== "custom" || stiffness.kFlat <= 0,
    },
    {
      label: "Belleville washer stiffness",
      symbol: "kw,bv",
      value: stiffness.kBelleville,
      units: "N/mm",
      formula: bellevilleAnalysis.anyFlattened ? "0 (flattened stack)" : "series stacks of krate/count or krate×count",
      hidden: stiffness.washerType !== "belleville" || !bellevilleAnalysis.stacks.length,
    },
    {
      label: "Washer stiffness, total",
      symbol: "kw",
      value: stiffness.kWasher,
      units: "N/mm",
      formula:
        stiffness.washerType === "belleville"
          ? "kw,bv"
          : "Ewasher×Aw,custom/Lw,custom",
    },
    { label: "Bolt effective stiffness, individual", symbol: "kb,e,ind", value: stiffness.kBoltEffectiveInd, units: "N/mm", formula: "kb×kw/(kb+kw)" },
    { label: "Flange effective stiffness", symbol: "kc", value: stiffness.kFlange, units: "N/mm", formula: "Ec×Ac/Lc" },
    { label: "Joint factor, bolt", symbol: "Cb", value: stiffness.cBolt, units: "—", formula: "kb,e/(kb,e+kc)" },
    { label: "Joint factor, flange", symbol: "Cf", value: stiffness.cFlange, units: "—", formula: "1−Cb" },
    { label: "Bolt load, individual (pressurized)", symbol: "Fb,ind", value: roomTemp.boltLoadInd, units: "N", formula: "Fb,ind,i+Cb×Fa,ind" },
    { label: "Flange load, individual (pressurized)", symbol: "Fc,ind", value: roomTemp.flangeLoadInd, units: "N", formula: "Fb,ind,i−Cf×Fa,ind" },
    { label: "Flange load, total (pressurized)", symbol: "Fc", value: roomTemp.flangeLoadTotal, units: "N", formula: "Fc,ind×Nbolts" },
    { label: "Bolt thermal mismatch growth", symbol: "Δl", value: thermal.deltaLength, units: "mm", formula: "(CTEbolt×Lbolt−CTEflange×Lc−CTEwasher×Lwasher)×ΔT" },
    { label: "Bolt strain final, at temp", symbol: "εbolt,th", value: thermal.thermalStrain, units: "—", formula: "Δl/Lbolt" },
    {
      label: "Thermal load-path stiffness",
      symbol: "kb,th",
      value: thermal.kThermal,
      units: "N/mm",
      formula: stiffness.kWasher > 0 ? "kb×kw/(kb+kw)" : "kb",
    },
    {
      label: "Bolt stress reduction, rigid washers",
      symbol: "Δσt,rigid",
      value: thermal.stressReductionRigid,
      units: "MPa",
      formula: "Ebolt×εbolt,th",
      hidden: Math.abs(thermal.stressReduction - thermal.stressReductionRigid) < 1e-6,
    },
    { label: "Bolt stress reduction, at temp", symbol: "Δσt,ind,th", value: thermal.stressReduction, units: "MPa", formula: "kb,th×Δl/At" },
    { label: "Bolt stress, individual, at temp", symbol: "σt,ind,th", value: heated.boltStressPreloadHeated, units: "MPa", formula: "σt,pre−Δσt,ind,th" },
    {
      label: "Bolt load, individual (pressurized), at temp",
      symbol: "Fb,ind,th",
      value: heated.boltLoadIndHeated,
      units: "N",
      formula: "Fb,ind−Δσt,ind,th×At",
    },
    {
      label: "Flange load, total (pressurized), at temp",
      symbol: "Fc,th",
      value: heated.flangeLoadTotalHeated,
      units: "N",
      formula: "Fc−Cf×Δσt,ind,th×At×Nbolts",
    },
    { label: "Shear stress, bolt, pressurized", symbol: "τb,pre", value: threadShear.boltPreload, units: "MPa", formula: "Fb,ind/Ab,s,th" },
    { label: "Shear stress, housing, pressurized", symbol: "τh,pre", value: threadShear.housingPreload, units: "MPa", formula: "Fb,ind/Ah,s,th" },
    { label: "Shear stress, bolt, pressurized at temp", symbol: "τb,th", value: threadShear.boltHeated, units: "MPa", formula: "Fb,ind,th/Ab,s,th" },
    { label: "Shear stress, housing, pressurized at temp", symbol: "τh,th", value: threadShear.housingHeated, units: "MPa", formula: "Fb,ind,th/Ah,s,th" },
    ...buildBellevilleResultSteps(isBellevilleWasherMode(inputs) ? bellevilleAnalysis : { stacks: [] }),
  ].filter((step) => !step.hidden);

  return {
    inputs,
    heated,
    heatedMin,
    geometry: {
      h,
      d2,
      xMm,
      kFactor,
      axialArea,
      tensileArea,
      tensileAreaStandard: tensileAreaInfo.standard,
      tensileAreaSource: tensileAreaInfo.source,
      washerArea: flangeAreaValue,
      customWasher: stiffness.customWasher,
      washerType: stiffness.washerType,
    },
    loads: {
      axialLoad,
      axialLoadInd,
      preloadTotal: nominal.preloadInd * inputs.nBolts,
      preloadInd: nominal.preloadInd,
      preloadIndMax: high.preloadInd,
      preloadIndMin: low.preloadInd,
      boltLoadInd: roomTemp.boltLoadInd,
      boltLoadIndMin: roomTempMin.boltLoadInd,
      boltLoadTotal: roomTemp.boltLoadTotal,
      boltLoadTotalMin: roomTempMin.boltLoadTotalMin,
      flangeLoadInd: roomTemp.flangeLoadInd,
      flangeLoadIndMin: roomTempMin.flangeLoadInd,
      flangeLoadTotal: roomTemp.flangeLoadTotal,
      flangeLoadTotalMin: roomTempMin.flangeLoadTotalMin,
    },
    stresses: {
      preload: {
        axial: nominal.preloadStress,
        shear: nominal.shearStress,
        vonMises: nominal.vonMisesStress,
        axialMax: high.preloadStress,
        shearMax: high.shearStress,
        vonMisesMax: high.vonMisesStress,
        axialMin: low.preloadStress,
        shearMin: low.shearStress,
        vonMisesMin: low.vonMisesStress,
      },
      heated: {
        preloadAxial: heated.boltStressPreloadHeated,
        pressurizedAxial: heated.boltStressHeated,
        pressurizedAxialMin: heatedMin.boltLoadIndHeatedMin / tensileArea,
      },
    },
    stiffness,
    thermal,
    threadShear,
    belleville: bellevilleAnalysis,
    factors: {
      boltYieldPreload: materialProps.yield20 / high.vonMisesStress,
      boltUltimatePreload: materialProps.ultimate20 / high.preloadStress,
      boltYieldHeatedPreload: materialProps.yield260 / heated.boltStressPreloadHeated,
      boltYieldFinalPreload: materialProps.yield260 / heated.boltStressHeated,
      flangeMinPreload: flangeFosMin,
      flangeNomPreload: flangeFosNom,
    },
    materialProps,
    torques: {
      nominal: inputs.torque,
      high: torqueHigh,
      low: torqueLow,
    },
    resultSteps,
  };
}

function solveForTargets(inputs, targets = { boltFos: 1.5, flangeFos: 0.1 }) {
  let bestPressure = inputs.q;
  let bestTorque = inputs.torque;
  let bestScore = Number.POSITIVE_INFINITY;

  for (let pressure = 50; pressure <= 250; pressure += 0.5) {
    for (let torque = 20; torque <= 200; torque += 0.5) {
      const result = calculate({ ...inputs, q: pressure, torque });
      const boltFos = result.factors.boltYieldPreload;
      const flangeFos = result.factors.flangeNomPreload;

      if (boltFos < targets.boltFos || flangeFos < targets.flangeFos) {
        continue;
      }

      const score = Math.abs(pressure - 140) + Math.abs(torque - 105) * 0.1;
      if (score < bestScore) {
        bestScore = score;
        bestPressure = pressure;
        bestTorque = torque;
      }
    }
  }

  return {
    q: bestPressure,
    torque: bestTorque,
    result: calculate({ ...inputs, q: bestPressure, torque: bestTorque }),
  };
}

window.BoltCalc = {
  calculate,
  solveForTargets,
};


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
