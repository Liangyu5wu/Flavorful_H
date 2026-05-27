"""Thin Python wrapper around 2HDMC CalcPhys and SusHi binaries."""

import os
import re
import subprocess
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = PROJECT_ROOT / "output"
CALC_PHYS = PROJECT_ROOT / "CalcPhys"
CALC_FLAVORFUL = PROJECT_ROOT / "CalcFlavorful"
SUSHI_DIR = PROJECT_ROOT / "SusHi-1.7.0"
SUSHI_BIN = SUSHI_DIR / "bin" / "sushi"
LHAPDF_PREFIX = PROJECT_ROOT / "deps" / "lhapdf"


def _parse_decay_block(text: str, pdg: int) -> tuple[float, dict[tuple[int, int], float]]:
    """Parse one DECAY block. Returns (total_width, {(id1,id2): BR})."""
    lines = text.splitlines()
    brs: dict[tuple[int, int], float] = {}
    width = 0.0
    in_block = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(f"DECAY") and stripped.split()[1] == str(pdg):
            width = float(stripped.split()[2])
            in_block = True
            continue
        if in_block:
            if stripped.startswith("DECAY") or stripped.startswith("BLOCK"):
                break
            if stripped.startswith("#") or not stripped:
                continue
            parts = stripped.split()
            if len(parts) >= 4:
                br = float(parts[0])
                id1, id2 = int(parts[2]), int(parts[3])
                brs[(id1, id2)] = br
    return width, brs


def calc_point(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type) -> dict | None:
    """Run CalcPhys for one parameter point. Returns dict of observables or None if invalid."""
    with tempfile.NamedTemporaryFile(suffix=".lha", delete=False) as f:
        lha_path = f.name

    cmd = [
        str(CALC_PHYS),
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb), str(int(yukawa_type)),
        lha_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        Path(lha_path).unlink(missing_ok=True)
        return None

    lha = Path(lha_path).read_text()
    Path(lha_path).unlink(missing_ok=True)

    w_top, br_top = _parse_decay_block(lha, 6)
    w_H, _ = _parse_decay_block(lha, 35)
    w_A, _ = _parse_decay_block(lha, 36)
    w_Hp, br_Hp = _parse_decay_block(lha, 37)

    return {
        "width_A": w_A,
        "width_H": w_H,
        "width_Hp": w_Hp,
        "br_t_Hpb": br_top.get((37, 5), 0.0),
        "br_Hp_cs": br_Hp.get((4, -3), 0.0),
        "br_Hp_cb": br_Hp.get((4, -5), 0.0),
        "br_Hp_Wh": br_Hp.get((24, 25), 0.0),
        "br_Hp_taunu": br_Hp.get((-15, 16), 0.0),
    }


def calc_point_full(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type) -> dict | None:
    """Like calc_point but returns all BRs for h, H, A, H+, top."""
    with tempfile.NamedTemporaryFile(suffix=".lha", delete=False) as f:
        lha_path = f.name

    cmd = [
        str(CALC_PHYS),
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb), str(int(yukawa_type)),
        lha_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        Path(lha_path).unlink(missing_ok=True)
        return None

    lha = Path(lha_path).read_text()
    Path(lha_path).unlink(missing_ok=True)

    w_top, br_top = _parse_decay_block(lha, 6)
    w_h, br_h = _parse_decay_block(lha, 25)
    w_H, br_H = _parse_decay_block(lha, 35)
    w_A, br_A = _parse_decay_block(lha, 36)
    w_Hp, br_Hp = _parse_decay_block(lha, 37)

    return {
        "GammaH": w_H, "GammaA": w_A, "Gammah": w_h,
        "GammaCh": w_Hp, "GammaTop": w_top,
        "br_H_ZZ": br_H.get((23, 23), 0.0),
        "br_H_WW": br_H.get((24, -24), 0.0),
        "br_H_tautau": br_H.get((15, -15), 0.0),
        "br_H_gammagamma": br_H.get((22, 22), 0.0),
        "br_H_hh": br_H.get((25, 25), 0.0),
        "br_H_tt": br_H.get((6, -6), 0.0),
        "br_H_bb": br_H.get((5, -5), 0.0),
        "br_h_ZZ": br_h.get((23, 23), 0.0),
        "br_h_WW": br_h.get((24, -24), 0.0),
        "br_h_tautau": br_h.get((15, -15), 0.0),
        "br_h_gammagamma": br_h.get((22, 22), 0.0),
        "br_h_bb": br_h.get((5, -5), 0.0),
        "br_A_tautau": br_A.get((15, -15), 0.0),
        "br_A_tt": br_A.get((6, -6), 0.0),
        "br_A_Zh": br_A.get((23, 25), 0.0),
        "br_A_bb": br_A.get((5, -5), 0.0),
        "br_A_gammagamma": br_A.get((22, 22), 0.0),
        "br_C_Wh": br_Hp.get((24, 25), 0.0),
        "br_C_tb": br_Hp.get((6, -5), 0.0),
        "br_C_cs": br_Hp.get((4, -3), 0.0),
        "br_C_cb": br_Hp.get((4, -5), 0.0),
        "br_C_taunu": br_Hp.get((-15, 16), 0.0),
        "br_t_bC": br_top.get((37, 5), 0.0),
    }


def calc_point_flavorful(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb,
                         rho_up, rho_down, rho_lepton,
                         rho_up_off=(0, 0, 0), rho_down_off=(0, 0, 0),
                         rho_lepton_off=(0, 0, 0)) -> dict | None:
    """Run CalcFlavorful with per-generation Yukawa ρ values.

    rho_up = (rho_u, rho_c, rho_t)          diagonal
    rho_up_off = (rho_uc, rho_ut, rho_ct)   off-diagonal (flavor-violating)
    Same pattern for down and lepton.
    """
    with tempfile.NamedTemporaryFile(suffix=".lha", delete=False) as f:
        lha_path = f.name

    cmd = [
        str(CALC_FLAVORFUL),
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb),
        *[str(r) for r in rho_up],
        *[str(r) for r in rho_down],
        *[str(r) for r in rho_lepton],
        lha_path,
        *[str(r) for r in rho_up_off],
        *[str(r) for r in rho_down_off],
        *[str(r) for r in rho_lepton_off],
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        Path(lha_path).unlink(missing_ok=True)
        return None

    lha = Path(lha_path).read_text()
    Path(lha_path).unlink(missing_ok=True)

    w_top, br_top = _parse_decay_block(lha, 6)
    w_h, br_h = _parse_decay_block(lha, 25)
    w_H, br_H = _parse_decay_block(lha, 35)
    w_A, br_A = _parse_decay_block(lha, 36)
    w_Hp, br_Hp = _parse_decay_block(lha, 37)

    return {
        "GammaH": w_H, "GammaA": w_A, "Gammah": w_h,
        "GammaCh": w_Hp, "GammaTop": w_top,
        "br_H_tt": br_H.get((6, -6), 0.0),
        "br_H_cc": br_H.get((4, -4), 0.0),
        "br_H_bb": br_H.get((5, -5), 0.0),
        "br_H_uu": br_H.get((2, -2), 0.0),
        "br_H_dd": br_H.get((1, -1), 0.0),
        "br_H_ss": br_H.get((3, -3), 0.0),
        "br_H_ee": br_H.get((11, -11), 0.0),
        "br_H_tc": br_H.get((6, -4), 0.0) + br_H.get((4, -6), 0.0),
        "br_H_tautau": br_H.get((15, -15), 0.0),
        "br_H_mumu": br_H.get((13, -13), 0.0),
        "br_H_taumu": br_H.get((15, -13), 0.0) + br_H.get((13, -15), 0.0),
        "br_H_WW": br_H.get((24, -24), 0.0),
        "br_H_ZZ": br_H.get((23, 23), 0.0),
        "br_H_hh": br_H.get((25, 25), 0.0),
        "br_H_gammagamma": br_H.get((22, 22), 0.0),
        "br_A_tt": br_A.get((6, -6), 0.0),
        "br_A_cc": br_A.get((4, -4), 0.0),
        "br_A_bb": br_A.get((5, -5), 0.0),
        "br_A_uu": br_A.get((2, -2), 0.0),
        "br_A_dd": br_A.get((1, -1), 0.0),
        "br_A_ss": br_A.get((3, -3), 0.0),
        "br_A_ee": br_A.get((11, -11), 0.0),
        "br_A_tc": br_A.get((6, -4), 0.0) + br_A.get((4, -6), 0.0),
        "br_A_tautau": br_A.get((15, -15), 0.0),
        "br_A_mumu": br_A.get((13, -13), 0.0),
        "br_A_taumu": br_A.get((15, -13), 0.0) + br_A.get((13, -15), 0.0),
        "br_A_Zh": br_A.get((23, 25), 0.0),
        "br_A_gammagamma": br_A.get((22, 22), 0.0),
        "br_C_tb": br_Hp.get((6, -5), 0.0),
        "br_C_cs": br_Hp.get((4, -3), 0.0),
        "br_C_cb": br_Hp.get((4, -5), 0.0),
        "br_C_taunu": br_Hp.get((-15, 16), 0.0),
        "br_C_munu": br_Hp.get((-13, 14), 0.0),
        "br_C_Wh": br_Hp.get((24, 25), 0.0),
        "br_t_bC": br_top.get((37, 5), 0.0),
    }


# --- SusHi wrapper ---

SUSHI_TEMPLATE = """\
Block SUSHI
  1   2		# model: 2HDM
  2   {higgs_id}	# 11=h, 12=H, 21=A
  3   0		# p-p
  4   {sqrt_s:.1f}d0	# sqrt(s) in GeV
  5   2		# ggH order: NNLO
  6   2		# bbH order: NNLO
  7   1		# EW: light quarks at NLO
 19   0		# silent
Block 2HDMC
 -1   0		# direct link
  1   2		# physical basis
  2   {yukawa_type}
  3   {tb}
  4   {m12:.8e}
 21   {mh:.8e}
 22   {mH:.8e}
 23   {mA:.8e}
 24   {mHp:.8e}
 25   {sba:.10e}
 26   0.d0
 27   0.d0
 50   1
Block SMINPUTS
  1   1.27934000e+02
  2   1.16637000e-05
  3   1.17200000e-01
  4   9.11876000e+01
  5   4.18000000e+00
  6   1.73300000e+02
  8   1.27500000e+00
Block DISTRIB
  1   0
Block SCALES
  1   0.5
  2   0.5
 11   1.0
 12   0.25
Block RENORMBOT
  1   0
  4   4.75d0
Block PDFSPEC
  1   MMHT2014lo68cl.LHgrid
  2   MMHT2014nlo68cl.LHgrid
  3   MMHT2014nnlo68cl.LHgrid
  4   MMHT2014nnlo68cl.LHgrid
 10   0
Block VEGAS
  1   10000
  2   5
  3   10
  4   2000
  5   5
 14   5000
 15   2
  6   0
  7   2000
  8   5
 17   5000
 18   2
  9   0
Block FACTORS
  1   0.d0
  2   1.d0
  3   1.d0
"""


def calc_xsec(mh, mH, mA, mHp, sba, m12_2, tb, yukawa_type, sqrt_s=13600.0) -> dict | None:
    """Run SusHi for h, H, A and return ggF+bbH cross sections in pb."""
    import math
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = f"{LHAPDF_PREFIX}/lib:{env.get('LD_LIBRARY_PATH', '')}"
    env["LHAPDF_DATA_PATH"] = str(LHAPDF_PREFIX / "share" / "LHAPDF")

    m12 = math.sqrt(abs(m12_2)) if m12_2 >= 0 else -math.sqrt(abs(m12_2))
    result = {}
    higgs_map = {"h": 11, "H": 12, "A": 21}

    for name, hid in higgs_map.items():
        tag = f"{os.getpid()}{name[0]}"
        in_path = str(SUSHI_DIR / f"{tag}.in")
        out_path = str(SUSHI_DIR / f"{tag}.out")
        with open(in_path, "w") as fin:
            fin.write(SUSHI_TEMPLATE.format(
                higgs_id=hid, sqrt_s=sqrt_s, yukawa_type=int(yukawa_type),
                tb=tb, m12=m12, mh=mh, mH=mH, mA=mA, mHp=mHp, sba=sba,
            ))

        proc = subprocess.run(
            [str(SUSHI_BIN), in_path, out_path],
            capture_output=True, text=True, timeout=120,
            cwd=str(SUSHI_DIR), env=env,
        )
        Path(in_path).unlink(missing_ok=True)
        if proc.returncode != 0 or not Path(out_path).exists():
            Path(out_path).unlink(missing_ok=True)
            return None

        out_text = Path(out_path).read_text()
        Path(out_path).unlink(missing_ok=True)

        # Parse xsec
        for block, key in [("SUSHIggh", "gg"), ("SUSHIbbh", "bb")]:
            m = re.search(rf"Block {block}.*?\n\s+1\s+([\d.eE+\-]+)", out_text)
            result[f"xsec_{name}_{key}"] = float(m.group(1)) if m else 0.0

    return result
