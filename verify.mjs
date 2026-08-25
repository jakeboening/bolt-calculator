globalThis.window = globalThis;

await import("./js/data.js");
await import("./js/materials.js");
await import("./js/calculator.js");

const { DEFAULT_INPUTS } = globalThis.BoltCalcData;
const { calculate } = globalThis.BoltCalc;

const result = calculate(DEFAULT_INPUTS);
console.log("At standard:", result.geometry.tensileArea);
console.log("At source:", result.geometry.tensileAreaSource);
console.log("steps:", result.resultSteps.length);
console.log("sample formula row:", result.resultSteps.find((s) => s.symbol === "At"));

const custom = calculate({ ...DEFAULT_INPUTS, customTensileArea: 332.01911022980704 });
console.log("At custom 332:", custom.geometry.tensileArea);
console.log("custom formula:", custom.resultSteps.find((s) => s.symbol === "At").formula);
