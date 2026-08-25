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
