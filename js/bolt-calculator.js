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

// Thread limits for the thread-shear areas, generated from src/boltcalc/data/threads_v1.csv
// (rows with data_quality "ok"). d and pitch in mm; Dsmin/Esmin are the minimum major and
// pitch diameters of the external thread, Knmax/Enmax the maximum minor and pitch diameters
// of the internal thread. tests/unit/test_browser_thread_shear.py keeps the two in step.
const THREADS = [
  { designation: "#1-64 UNC", fit: "2A/2B", d: 1.8542, pitch: 0.396875, Dsmin: 1.74244, Esmin: 1.53162, Knmax: 1.58242, Enmax: 1.64592 },
  { designation: "#2-56 UNC", fit: "2A/2B", d: 2.1844, pitch: 0.453571, Dsmin: 2.06502, Esmin: 1.82118, Knmax: 1.87198, Enmax: 1.96088 },
  { designation: "#4-40 UNC", fit: "2A/2B", d: 2.8448, pitch: 0.635, Dsmin: 2.69494, Esmin: 2.3495, Knmax: 2.38506, Enmax: 2.51714 },
  { designation: "#5-40 UNC", fit: "2A/2B", d: 3.175, pitch: 0.635, Dsmin: 3.02514, Esmin: 2.67716, Knmax: 2.69748, Enmax: 2.84734 },
  { designation: "#6-32 UNC", fit: "2A/2B", d: 3.5052, pitch: 0.79375, Dsmin: 3.33248, Esmin: 2.89814, Knmax: 2.8956, Enmax: 3.08356 },
  { designation: "#8-32 UNC", fit: "2A/2B", d: 4.1656, pitch: 0.79375, Dsmin: 3.99034, Esmin: 3.55346, Knmax: 3.5306, Enmax: 3.7465 },
  { designation: "#10-24 UNC", fit: "2A/2B", d: 4.826, pitch: 1.058333, Dsmin: 4.61772, Esmin: 4.02844, Knmax: 3.9624, Enmax: 4.24688 },
  { designation: "#12-24 UNC", fit: "2A/2B", d: 5.4864, pitch: 1.058333, Dsmin: 5.27812, Esmin: 4.6863, Knmax: 4.5974, Enmax: 4.90982 },
  { designation: "1/4-20 UNC", fit: "2A/2B", d: 6.35, pitch: 1.27, Dsmin: 6.11632, Esmin: 5.40258, Knmax: 5.2578, Enmax: 5.64896 },
  { designation: "5/16-18 UNC", fit: "2A/2B", d: 7.9375, pitch: 1.411111, Dsmin: 7.68604, Esmin: 6.88848, Knmax: 6.731, Enmax: 7.15518 },
  { designation: "3/8-16 UNC", fit: "2A/2B", d: 9.525, pitch: 1.5875, Dsmin: 9.25322, Esmin: 8.34898, Knmax: 8.1534, Enmax: 8.63854 },
  { designation: "7/16-14 UNC", fit: "2A/2B", d: 11.1125, pitch: 1.814286, Dsmin: 10.81532, Esmin: 9.779, Knmax: 9.5504, Enmax: 10.08888 },
  { designation: "1/2-13 UNC", fit: "2A/2B", d: 12.7, pitch: 1.953846, Dsmin: 12.38504, Esmin: 11.2649, Knmax: 11.0236, Enmax: 11.5951 },
  { designation: "9/16-12 UNC", fit: "2A/2B", d: 14.2875, pitch: 2.116667, Dsmin: 13.9573, Esmin: 12.74064, Knmax: 12.446, Enmax: 13.08608 },
  { designation: "5/8-11 UNC", fit: "2A/2B", d: 15.875, pitch: 2.309091, Dsmin: 15.52702, Esmin: 14.19606, Knmax: 13.8684, Enmax: 14.55928 },
  { designation: "3/4-10 UNC", fit: "2A/2B", d: 19.05, pitch: 2.54, Dsmin: 18.67662, Esmin: 17.20342, Knmax: 16.8402, Enmax: 17.59458 },
  { designation: "7/8-9 UNC", fit: "2A/2B", d: 22.225, pitch: 2.822222, Dsmin: 21.82368, Esmin: 20.18284, Knmax: 19.7612, Enmax: 20.5994 },
  { designation: "1-8 UNC", fit: "2A/2B", d: 25.4, pitch: 3.175, Dsmin: 24.9682, Esmin: 23.114, Knmax: 22.606, Enmax: 23.56104 },
  { designation: "1 1/8-7 UNC", fit: "2A/2B", d: 28.575, pitch: 3.628571, Dsmin: 28.10256, Esmin: 25.97912, Knmax: 25.3492, Enmax: 26.45664 },
  { designation: "1 1/4-7 UNC", fit: "2A/2B", d: 31.75, pitch: 3.628571, Dsmin: 31.27756, Esmin: 29.14904, Knmax: 28.5242, Enmax: 29.63672 },
  { designation: "1 3/8-6 UNC", fit: "2A/2B", d: 34.925, pitch: 4.233333, Dsmin: 34.40176, Esmin: 31.91002, Knmax: 31.115, Enmax: 32.43834 },
  { designation: "1 1/2-6 UNC", fit: "2A/2B", d: 38.1, pitch: 4.233333, Dsmin: 37.57676, Esmin: 35.08248, Knmax: 35.34918, Enmax: 35.61588 },
  { designation: "#0-80 UNF", fit: "2A/2B", d: 1.524, pitch: 0.3175, Dsmin: 1.43002, Esmin: 1.25984, Knmax: 1.30556, Enmax: 1.37668 },
  { designation: "#1-72 UNF", fit: "2A/2B", d: 1.8542, pitch: 0.352778, Dsmin: 1.75006, Esmin: 1.5621, Knmax: 1.6129, Enmax: 1.6891 },
  { designation: "#2-64 UNF", fit: "2A/2B", d: 2.1844, pitch: 0.396875, Dsmin: 2.07264, Esmin: 1.86182, Knmax: 1.91262, Enmax: 1.99644 },
  { designation: "#3-56 UNF", fit: "2A/2B", d: 2.5146, pitch: 0.453571, Dsmin: 2.39268, Esmin: 2.1463, Knmax: 2.1971, Enmax: 2.29108 },
  { designation: "#4-48 UNF", fit: "2A/2B", d: 2.8448, pitch: 0.529167, Dsmin: 2.71272, Esmin: 2.42316, Knmax: 2.45872, Enmax: 2.58064 },
  { designation: "#5-44 UNF", fit: "2A/2B", d: 3.175, pitch: 0.577273, Dsmin: 3.0353, Esmin: 2.7178, Knmax: 2.74066, Enmax: 2.88036 },
  { designation: "#6-40 UNF", fit: "2A/2B", d: 3.5052, pitch: 0.635, Dsmin: 3.35534, Esmin: 3.00736, Knmax: 3.0226, Enmax: 3.18008 },
  { designation: "#8-36 UNF", fit: "2A/2B", d: 4.1656, pitch: 0.705556, Dsmin: 4.00558, Esmin: 3.61696, Knmax: 3.6068, Enmax: 3.79984 },
  { designation: "#10-32 UNF", fit: "2A/2B", d: 4.826, pitch: 0.79375, Dsmin: 4.65074, Esmin: 4.21132, Knmax: 4.1656, Enmax: 4.40944 },
  { designation: "#12-28 UNF", fit: "2A/2B", d: 5.4864, pitch: 0.907143, Dsmin: 5.2959, Esmin: 4.79044, Knmax: 4.7244, Enmax: 5.0038 },
  { designation: "1/4-28 UNF", fit: "2A/2B", d: 6.35, pitch: 0.907143, Dsmin: 6.1595, Esmin: 5.6515, Knmax: 5.588, Enmax: 5.86994 },
  { designation: "5/16-24 UNF", fit: "2A/2B", d: 7.9375, pitch: 1.058333, Dsmin: 7.72668, Esmin: 7.12724, Knmax: 7.0358, Enmax: 7.37108 },
  { designation: "3/8-24 UNF", fit: "2A/2B", d: 9.525, pitch: 1.058333, Dsmin: 9.31418, Esmin: 8.7122, Knmax: 8.636, Enmax: 8.96112 },
  { designation: "7/16-20 UNF", fit: "2A/2B", d: 11.1125, pitch: 1.27, Dsmin: 10.87374, Esmin: 10.1473, Knmax: 10.033, Enmax: 10.42416 },
  { designation: "1/2-20 UNF", fit: "2A/2B", d: 12.7, pitch: 1.27, Dsmin: 12.46124, Esmin: 11.73226, Knmax: 11.6078, Enmax: 12.01674 },
  { designation: "5/8-18 UNF", fit: "2A/2B", d: 15.875, pitch: 1.411111, Dsmin: 15.61846, Esmin: 14.80312, Knmax: 14.6812, Enmax: 15.11046 },
  { designation: "3/4-16 UNF", fit: "2A/2B", d: 19.05, pitch: 1.5875, Dsmin: 18.77314, Esmin: 17.85366, Knmax: 17.6784, Enmax: 18.18386 },
  { designation: "7/8-14 UNF", fit: "2A/2B", d: 22.225, pitch: 1.814286, Dsmin: 21.92274, Esmin: 20.86864, Knmax: 20.6756, Enmax: 21.22424 },
  { designation: "1-12 UNF", fit: "2A/2B", d: 25.4, pitch: 2.116667, Dsmin: 25.06472, Esmin: 23.83028, Knmax: 23.5712, Enmax: 24.2189 },
  { designation: "1 1/8-12 UNF", fit: "2A/2B", d: 28.575, pitch: 2.116667, Dsmin: 28.23972, Esmin: 27.00274, Knmax: 26.7462, Enmax: 27.39898 },
  { designation: "1 1/4-12 UNF", fit: "2A/2B", d: 31.75, pitch: 2.116667, Dsmin: 31.41472, Esmin: 30.17266, Knmax: 29.9212, Enmax: 30.57906 },
  { designation: "1 3/8-12 UNF", fit: "2A/2B", d: 34.925, pitch: 2.116667, Dsmin: 34.58718, Esmin: 33.34258, Knmax: 33.0962, Enmax: 33.75914 },
  { designation: "1 1/2-12 UNF", fit: "2A/2B", d: 38.1, pitch: 2.116667, Dsmin: 37.76218, Esmin: 36.51504, Knmax: 36.2712, Enmax: 36.93668 },
  { designation: "3/4-20 UNEF", fit: "2A/2B", d: 19.05, pitch: 1.27, Dsmin: 18.81124, Esmin: 18.07972, Knmax: 17.9578, Enmax: 18.36928 },
  { designation: "7/8-32 UN", fit: "2A/2B", d: 22.225, pitch: 0.79375, Dsmin: 22.19706, Esmin: 21.59, Knmax: 21.5646, Enmax: 21.82876 },
  { designation: "1 5/8-14 UN", fit: "2A/2B", d: 41.275, pitch: 1.814286, Dsmin: 40.9702, Esmin: 39.91356, Knmax: 39.7256, Enmax: 40.27932 },
  { designation: "1 3/4-6 UN", fit: "2A/2B", d: 44.45, pitch: 4.233333, Dsmin: 43.92422, Esmin: 41.42486, Knmax: 40.64, Enmax: 41.9735 },
  { designation: "1 3/4-8 UN", fit: "2A/2B", d: 44.45, pitch: 3.175, Dsmin: 44.01058, Esmin: 42.1386, Knmax: 41.656, Enmax: 42.63644 },
  { designation: "1 3/4-12 UN", fit: "2A/2B", d: 44.45, pitch: 2.116667, Dsmin: 44.11472, Esmin: 42.87774, Knmax: 42.6212, Enmax: 43.27398 },
  { designation: "1 3/4-16 UN", fit: "2A/2B", d: 44.45, pitch: 1.5875, Dsmin: 44.1706, Esmin: 43.2435, Knmax: 43.0784, Enmax: 43.59402 },
  { designation: "1 3/4-20 UN", fit: "2A/2B", d: 44.45, pitch: 1.27, Dsmin: 44.20616, Esmin: 43.46448, Knmax: 43.3578, Enmax: 43.78452 },
  { designation: "1 7/8-16 UN", fit: "2A/2B", d: 47.625, pitch: 1.5875, Dsmin: 47.3456, Esmin: 46.4185, Knmax: 46.2534, Enmax: 46.76902 },
  { designation: "2-16 UN", fit: "2A/2B", d: 50.8, pitch: 1.5875, Dsmin: 50.5206, Esmin: 49.59096, Knmax: 49.4284, Enmax: 49.94656 },
  { designation: "2-20 UN", fit: "2A/2B", d: 50.8, pitch: 1.27, Dsmin: 50.55616, Esmin: 49.81194, Knmax: 49.7078, Enmax: 50.13706 },
  { designation: "2 1/8-16 UN", fit: "2A/2B", d: 53.975, pitch: 1.5875, Dsmin: 53.6956, Esmin: 52.76596, Knmax: 52.6034, Enmax: 53.12156 },
  { designation: "2 1/4-12 UN", fit: "2A/2B", d: 57.15, pitch: 2.116667, Dsmin: 56.81472, Esmin: 55.5752, Knmax: 55.3212, Enmax: 55.97652 },
  { designation: "2 1/4-16 UN", fit: "2A/2B", d: 57.15, pitch: 1.5875, Dsmin: 56.8706, Esmin: 55.94096, Knmax: 55.7784, Enmax: 56.29656 },
  { designation: "2 3/8-12 UN", fit: "2A/2B", d: 60.325, pitch: 2.116667, Dsmin: 59.98718, Esmin: 58.74512, Knmax: 58.4962, Enmax: 59.1566 },
  { designation: "2 3/8-16 UN", fit: "2A/2B", d: 60.325, pitch: 1.5875, Dsmin: 60.04306, Esmin: 59.11088, Knmax: 58.9534, Enmax: 59.47664 },
  { designation: "2 1/2-12 UN", fit: "2A/2B", d: 63.5, pitch: 2.116667, Dsmin: 63.16218, Esmin: 61.92012, Knmax: 61.6712, Enmax: 62.3316 },
  { designation: "2 1/2-16 UN", fit: "2A/2B", d: 63.5, pitch: 1.5875, Dsmin: 62.20206, Esmin: 62.28588, Knmax: 62.1284, Enmax: 62.65164 },
  { designation: "2 3/4-16 UN", fit: "2A/2B", d: 69.85, pitch: 1.5875, Dsmin: 69.56806, Esmin: 68.63588, Knmax: 68.4784, Enmax: 69.00164 },
  { designation: "2 3/4-20 UN", fit: "2A/2B", d: 69.85, pitch: 1.27, Dsmin: 69.60616, Esmin: 68.85686, Knmax: 68.7578, Enmax: 69.19214 },
  { designation: "3-16 UN", fit: "2A/2B", d: 76.2, pitch: 1.5875, Dsmin: 75.91806, Esmin: 74.98334, Knmax: 74.8284, Enmax: 75.35418 },
  { designation: "3-20 UN", fit: "2A/2B", d: 76.2, pitch: 1.27, Dsmin: 75.95362, Esmin: 75.20178, Knmax: 75.1078, Enmax: 75.54722 },
  { designation: "M1.6x0.35", fit: "6g", d: 1.6, pitch: 0.35, Dsmin: 1.496, Esmin: 1.291, Knmax: 1.321, Enmax: 1.458 },
  { designation: "M2x0.4", fit: "6g", d: 2, pitch: 0.4, Dsmin: 1.886, Esmin: 1.548, Knmax: 1.679, Enmax: 1.83 },
  { designation: "M2.5x0.45", fit: "6g", d: 2.5, pitch: 0.45, Dsmin: 2.38, Esmin: 2.117, Knmax: 2.138, Enmax: 2.303 },
  { designation: "M3x0.5", fit: "6g", d: 3, pitch: 0.5, Dsmin: 2.874, Esmin: 2.58, Knmax: 2.599, Enmax: 2.775 },
  { designation: "M3.5x0.6", fit: "6g", d: 3.5, pitch: 0.6, Dsmin: 3.354, Esmin: 3.004, Knmax: 3.01, Enmax: 3.222 },
  { designation: "M4x0.7", fit: "6g", d: 4, pitch: 0.7, Dsmin: 3.838, Esmin: 3.433, Knmax: 3.422, Enmax: 3.663 },
  { designation: "M5x0.8", fit: "6g", d: 5, pitch: 0.8, Dsmin: 4.826, Esmin: 4.361, Knmax: 4.334, Enmax: 4.605 },
  { designation: "M6x1", fit: "6g", d: 6, pitch: 1, Dsmin: 5.794, Esmin: 5.212, Knmax: 5.153, Enmax: 5.5 },
  { designation: "M8x1.25", fit: "6g", d: 8, pitch: 1.25, Dsmin: 7.76, Esmin: 7.042, Knmax: 6.912, Enmax: 7.348 },
  { designation: "M8x1", fit: "6g", d: 8, pitch: 1, Dsmin: 7.794, Esmin: 7.212, Knmax: 7.153, Enmax: 7.5 },
  { designation: "M10x1.5", fit: "6g", d: 10, pitch: 1.5, Dsmin: 9.732, Esmin: 8.862, Knmax: 8.676, Enmax: 9.206 },
  { designation: "M10x1.25", fit: "6g", d: 10, pitch: 1.25, Dsmin: 9.76, Esmin: 9.042, Knmax: 8.912, Enmax: 9.348 },
  { designation: "M10x0.75", fit: "6g", d: 10, pitch: 0.75, Dsmin: 9.838, Esmin: 9.391, Knmax: 9.378, Enmax: 9.645 },
  { designation: "M12x1.75", fit: "6g", d: 12, pitch: 1.75, Dsmin: 11.701, Esmin: 10.679, Knmax: 10.441, Enmax: 11.063 },
  { designation: "M12x1.5", fit: "6g", d: 12, pitch: 1.5, Dsmin: 11.732, Esmin: 10.854, Knmax: 10.676, Enmax: 11.216 },
  { designation: "M12x1.25", fit: "6g", d: 12, pitch: 1.25, Dsmin: 11.76, Esmin: 11.028, Knmax: 10.912, Enmax: 11.368 },
  { designation: "M12x1", fit: "6g", d: 12, pitch: 1, Dsmin: 11.794, Esmin: 11.206, Knmax: 11.153, Enmax: 11.51 },
  { designation: "M14x2", fit: "6g", d: 14, pitch: 2, Dsmin: 13.682, Esmin: 12.503, Knmax: 12.21, Enmax: 12.913 },
  { designation: "M14x1.5", fit: "6g", d: 14, pitch: 1.5, Dsmin: 13.732, Esmin: 12.854, Knmax: 12.676, Enmax: 13.216 },
  { designation: "M15x1", fit: "6g", d: 15, pitch: 1, Dsmin: 14.794, Esmin: 14.206, Knmax: 14.153, Enmax: 14.51 },
  { designation: "M16x2", fit: "6g", d: 16, pitch: 2, Dsmin: 15.682, Esmin: 14.503, Knmax: 14.21, Enmax: 14.913 },
  { designation: "M16x1.5", fit: "6g", d: 16, pitch: 1.5, Dsmin: 15.732, Esmin: 14.854, Knmax: 14.676, Enmax: 15.216 },
  { designation: "M17x1", fit: "6g", d: 17, pitch: 1, Dsmin: 16.794, Esmin: 16.206, Knmax: 16.153, Enmax: 16.51 },
  { designation: "M18x1.5", fit: "6g", d: 18, pitch: 1.5, Dsmin: 17.732, Esmin: 16.854, Knmax: 16.676, Enmax: 17.216 },
  { designation: "M20x2.5", fit: "6g", d: 20, pitch: 2.5, Dsmin: 19.623, Esmin: 18.164, Knmax: 17.744, Enmax: 18.6 },
  { designation: "M20x1.5", fit: "6g", d: 20, pitch: 1.5, Dsmin: 19.732, Esmin: 18.854, Knmax: 18.676, Enmax: 19.216 },
  { designation: "M20x1", fit: "6g", d: 20, pitch: 1, Dsmin: 19.794, Esmin: 19.206, Knmax: 19.153, Enmax: 19.51 },
  { designation: "M22x2.5", fit: "6g", d: 22, pitch: 2.5, Dsmin: 21.623, Esmin: 20.164, Knmax: 19.744, Enmax: 20.6 },
  { designation: "M22x1.5", fit: "6g", d: 22, pitch: 1.5, Dsmin: 21.732, Esmin: 20.854, Knmax: 20.676, Enmax: 21.216 },
  { designation: "M24x3", fit: "6g", d: 24, pitch: 3, Dsmin: 23.577, Esmin: 21.803, Knmax: 21.252, Enmax: 22.316 },
  { designation: "M24x2", fit: "6g", d: 24, pitch: 2, Dsmin: 23.682, Esmin: 22.493, Knmax: 22.21, Enmax: 22.925 },
  { designation: "M25x1.5", fit: "6g", d: 25, pitch: 1.5, Dsmin: 24.732, Esmin: 23.844, Knmax: 23.676, Enmax: 24.226 },
  { designation: "M27x3", fit: "6g", d: 26.684825, pitch: 3, Dsmin: 26.577, Esmin: 24.803, Knmax: 24.252, Enmax: 25.316 },
  { designation: "M27x2", fit: "6g", d: 27, pitch: 2, Dsmin: 26.682, Esmin: 25.493, Knmax: 25.21, Enmax: 25.925 },
  { designation: "M30x3.5", fit: "6g", d: 30, pitch: 3.5, Dsmin: 29.522, Esmin: 27.462, Knmax: 26.771, Enmax: 28.007 },
  { designation: "M30x2", fit: "6g", d: 30, pitch: 2, Dsmin: 29.682, Esmin: 28.493, Knmax: 28.21, Enmax: 28.925 },
  { designation: "M30x1.5", fit: "6g", d: 30, pitch: 1.5, Dsmin: 29.732, Esmin: 28.844, Knmax: 28.676, Enmax: 29.226 },
];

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
  THREADS,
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
