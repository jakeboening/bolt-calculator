"""Unit conversion constants.  Internal units everywhere: mm, N, MPa, N*mm, K.

Convert at the edges only (fixtures in lbf/in/psi, user-facing torque in
ft*lb or N*m).  Factors are exact where defined exactly.
"""

IN_TO_MM = 25.4                    # exact
IN2_TO_MM2 = IN_TO_MM ** 2         # 645.16 exact
LBF_TO_N = 4.4482216152605         # exact
PSI_TO_MPA = LBF_TO_N / IN2_TO_MM2  # 6.894757...e-3
INLBF_TO_NMM = LBF_TO_N * IN_TO_MM  # 112.984829...
FTLB_TO_NMM = INLBF_TO_NMM * 12.0
NM_TO_NMM = 1000.0

MM_TO_IN = 1.0 / IN_TO_MM
N_TO_LBF = 1.0 / LBF_TO_N
MPA_TO_PSI = 1.0 / PSI_TO_MPA
NMM_TO_INLBF = 1.0 / INLBF_TO_NMM
