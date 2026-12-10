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

const THREAD_SHEAR_AREA_FORMULA = {
  external: "π·Kn,max/Pthd·(Pthd/2+0.57735·(Es,min−Kn,max))×Lb,th",
  internal: "π·Ds,min/Pthd·(Pthd/2+0.57735·(Ds,min−En,max))×Lb,th",
};

function formatThreadLimit(value) {
  return Number(value).toFixed(3);
}

function findThreadRow(dThd, pThd) {
  const table = (window.BoltCalcData && window.BoltCalcData.THREADS) || [];
  return table.find((row) => Math.abs(row.d - dThd) <= 0.005 && Math.abs(row.pitch - pThd) <= 0.005) || null;
}

// Thread shear areas per mm of engagement, Machinery's Handbook 24th ed. pp. 1324-1325
// (the forms of src/boltcalc/analytical/threads.py), with n = 1/Pthd threads per mm:
//   external thread  As' = π·n·Kn,max·(1/(2n) + 0.57735·(Es,min − Kn,max))
//   internal thread  An' = π·n·Ds,min·(1/(2n) + 0.57735·(Ds,min − En,max))
// The limits come from BoltCalcData.THREADS; a thread that is not in the table uses its
// basic profile (no tolerances), which gives larger areas than any tolerance class.
function threadShearAreasPerMm(dThd, pThd) {
  const row = findThreadRow(dThd, pThd);
  const d2Basic = dThd - 0.649519 * pThd;
  const limits = row
    ? { Dsmin: row.Dsmin, Esmin: row.Esmin, Knmax: row.Knmax, Enmax: row.Enmax }
    : { Dsmin: dThd, Esmin: d2Basic, Knmax: dThd - 1.082532 * pThd, Enmax: d2Basic };
  const n = 1 / pThd;
  return {
    external: PI * n * limits.Knmax * (1 / (2 * n) + 0.57735 * (limits.Esmin - limits.Knmax)),
    internal: PI * n * limits.Dsmin * (1 / (2 * n) + 0.57735 * (limits.Dsmin - limits.Enmax)),
    limits,
    source: row ? `${row.designation} ${row.fit}` : "basic profile (thread not in table)",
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

  // A bolt carries the external thread and the housing the internal one; a B-nut is the
  // internally threaded member, so the roles swap.
  const threadAreas = threadShearAreasPerMm(inputs.dThd, inputs.pThd);
  const boltThread = inputs.boltType === "bnut" ? "internal" : "external";
  const housingThread = boltThread === "internal" ? "external" : "internal";
  const aplBoltThread = threadAreas[boltThread];
  const aplHousingThread = threadAreas[housingThread];
  const shearAreaBolt = aplBoltThread * inputs.lHousingThread;
  const shearAreaHousing = aplHousingThread * inputs.lHousingThread;

  const flangeFosMin =
    heatedMin.flangeLoadTotalHeatedMin / (heatedMin.flangeLoadTotalHeatedMin + axialLoad);
  const flangeFosNom = heated.flangeLoadTotalHeated / (heated.flangeLoadTotalHeated + axialLoad);

  const threadShear = {
    lHousingThread: inputs.lHousingThread,
    threadSource: threadAreas.source,
    threadLimits: threadAreas.limits,
    boltThread,
    housingThread,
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
    {
      label: "Thread limits for shear areas",
      symbol: "",
      value: threadShear.threadSource,
      units: "mm",
      formula: `Ds,min ${formatThreadLimit(threadShear.threadLimits.Dsmin)}, Es,min ${formatThreadLimit(threadShear.threadLimits.Esmin)}, Kn,max ${formatThreadLimit(threadShear.threadLimits.Knmax)}, En,max ${formatThreadLimit(threadShear.threadLimits.Enmax)}`,
    },
    {
      label: `Thread shear area, bolt (${threadShear.boltThread} thread)`,
      symbol: "Ab,s,th",
      value: threadShear.shearAreaBolt,
      units: "mm²",
      formula: THREAD_SHEAR_AREA_FORMULA[threadShear.boltThread],
    },
    {
      label: `Thread shear area, housing (${threadShear.housingThread} thread)`,
      symbol: "Ah,s,th",
      value: threadShear.shearAreaHousing,
      units: "mm²",
      formula: THREAD_SHEAR_AREA_FORMULA[threadShear.housingThread],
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
