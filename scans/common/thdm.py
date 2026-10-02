"""Thin Python wrapper around 2HDMC CalcPhys and SusHi binaries."""

import os
import re
import subprocess
import tempfile
from collections.abc import Callable, Iterable
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = PROJECT_ROOT / "output"
CALC_PHYS = PROJECT_ROOT / "CalcPhys"
CALC_FLAVORFUL = PROJECT_ROOT / "CalcFlavorful"
SUSHI_DIR = PROJECT_ROOT / "SusHi-1.7.0"
SUSHI_BIN = SUSHI_DIR / "bin" / "sushi"
LHAPDF_PREFIX = PROJECT_ROOT / "deps" / "lhapdf"

# Top pole mass 2HDMC uses internally (SM.h:mt_p). Every branching ratio and
# decay threshold below comes out of 2HDMC, so this -- not the SusHi SMINPUTS
# value, and not a round 173 -- is the mass those numbers correspond to.
MT_POLE = 172.5


class TwoHDMCError(RuntimeError):
    """A 2HDMC front-end binary is missing or could not be run."""


# All calc_point* functions take sin(beta-alpha) only, which does not fix the
# sign of cos(beta-alpha): 2HDMC reconstructs the positive root. Points with
# cos(beta-alpha) < 0 are therefore NOT reachable through this interface, and
# asking for one silently returns the cos(beta-alpha) > 0 answer instead.
# Measured against the ATLAS ntuple over 150 non-aligned points per sign:
# cos(beta-alpha) > 0 agrees to 1.1e-05, cos(beta-alpha) < 0 is off by O(10).
# The h/H sector is what breaks; A and H+ are insensitive to the sign.
# Every scan here uses sba = 1 or cos(beta-alpha) = +0.05, so none is affected.


def _parse_decay_block(text: str, pdg: int) -> tuple[float, dict[tuple[int, int], float]]:
    """Parse one DECAY block. Returns (total_width, {(id1,id2): BR}).

    2HDMC only writes decay lines with BR > 0 (DecayTable.cpp), so a mode that
    is closed or below its EPS threshold is absent from the block rather than
    listed as zero. Look modes up with ``.get(key, 0.0)``.
    """
    brs: dict[tuple[int, int], float] = {}
    width = 0.0
    in_block = False
    for line in text.splitlines():
        stripped = line.strip()
        parts = stripped.split()
        keyword = parts[0].upper() if parts else ""
        if keyword == "DECAY" and len(parts) >= 3 and parts[1] == str(pdg):
            width = float(parts[2])
            in_block = True
            continue
        if in_block:
            # Case-insensitive: 2HDMC writes "Block MASS" before the decays but
            # "BLOCK MGUSER" after them, and only the latter terminates the
            # last DECAY block.
            if keyword in ("DECAY", "BLOCK"):
                break
            if stripped.startswith("#") or not stripped:
                continue
            if len(parts) >= 4:
                brs[(int(parts[2]), int(parts[3]))] = float(parts[0])
    return width, brs


def _parse_theory_checks(text: str) -> dict[str, int]:
    """Parse the THDMCHECK block appended by CalcPhys/CalcFlavorful.

    Returns 1/0 per check, or -1 when the block is absent (binary predates it).
    """
    keys = {1: "stability", 2: "unitarity", 3: "perturbativity"}
    checks = dict.fromkeys(keys.values(), -1)
    in_block = False
    for line in text.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0].upper() == "BLOCK":
            in_block = len(parts) >= 2 and parts[1].upper() == "THDMCHECK"
            continue
        if in_block and parts[0].isdigit() and len(parts) >= 2:
            key = keys.get(int(parts[0]))
            if key is not None:
                checks[key] = int(parts[1])
    return checks


def _sum_br(brs: dict[tuple[int, int], float],
            pairs: Iterable[tuple[int, int]]) -> float:
    """Total BR over a set of (id1, id2) final states."""
    return sum(brs.get(pair, 0.0) for pair in pairs)


# --- Channel tables -----------------------------------------------------------
# Heavier generation first, so the names match the columns already in use
# (tc, taumu) and extend consistently (bs, taue, ...).
_UP = {"t": 6, "c": 4, "u": 2}
_DOWN = {"b": 5, "s": 3, "d": 1}
_LEPTON = {"tau": 15, "mu": 13, "e": 11}
_NEUTRINOS = (12, 14, 16)


def _neutral_ff_channels() -> dict[str, tuple[tuple[int, int], ...]]:
    """name -> final states to sum, for h/H/A into a fermion pair.

    2HDMC emits a flavour-violating mode as both orderings (H -> t cbar and
    H -> c tbar are separate lines); a channel sums them.
    """
    channels: dict[str, tuple[tuple[int, int], ...]] = {}
    for sector in (_UP, _DOWN, _LEPTON):
        names = list(sector)
        for i, a in enumerate(names):
            for b in names[i:]:
                if a == b:
                    channels[f"{a}{a}"] = ((sector[a], -sector[a]),)
                else:
                    channels[f"{a}{b}"] = ((sector[a], -sector[b]),
                                           (sector[b], -sector[a]))
    return channels


def _charged_channels() -> dict[str, tuple[tuple[int, int], ...]]:
    """name -> final states to sum, for H+ into a fermion pair.

    Charged-lepton modes are summed over neutrino generations: the neutrino
    flavour is not observable, and a flavourful rho_L splits H+ -> tau nu into
    three lines (DecayTable.cpp prints -lPDG[i], nPDG[j]).
    """
    channels: dict[str, tuple[tuple[int, int], ...]] = {}
    for up, up_pdg in _UP.items():
        for down, down_pdg in _DOWN.items():
            channels[f"{up}{down}"] = ((up_pdg, -down_pdg),)
    for lep, lep_pdg in _LEPTON.items():
        channels[f"{lep}nu"] = tuple((-lep_pdg, nu) for nu in _NEUTRINOS)
    return channels


NEUTRAL_FF_CHANNELS = _neutral_ff_channels()
CHARGED_FF_CHANNELS = _charged_channels()

# Loop-induced and bosonic modes, per particle.
_NEUTRAL_BOSONIC = {
    "gammagamma": ((22, 22),),
    "Zgamma": ((23, 22),),
    "gg": ((21, 21),),
    "WW": ((24, -24),),
    "ZZ": ((23, 23),),
}
H_BOSONIC = {**_NEUTRAL_BOSONIC, "hh": ((25, 25),)}
A_BOSONIC = {**_NEUTRAL_BOSONIC, "Zh": ((23, 25),)}
HP_BOSONIC = {"Wh": ((24, 25),)}


def _require_binary(binary: Path) -> None:
    if not binary.exists():
        raise TwoHDMCError(
            f"{binary.name} not found at {binary}. Build it with:\n"
            f"    make -C {PROJECT_ROOT} scans"
        )


def _run_lha(binary: Path, argv_for: Callable[[str], list[str]],
             timeout: float = 30.0) -> str | None:
    """Run a 2HDMC front-end and return the LesHouches text it wrote.

    Returns None if 2HDMC rejected the parameter point or the run timed out.
    Raises TwoHDMCError if the binary is missing, rather than letting a bare
    FileNotFoundError abort a whole scan.
    """
    _require_binary(binary)
    env = os.environ.copy()
    env.setdefault("TWOHDMC_QUIET", "1")

    fd, lha_path = tempfile.mkstemp(suffix=".lha")
    os.close(fd)
    try:
        proc = subprocess.run([str(binary), *argv_for(lha_path)],
                              capture_output=True, text=True,
                              timeout=timeout, env=env)
        if proc.returncode != 0:
            return None
        return Path(lha_path).read_text()
    except subprocess.TimeoutExpired:
        return None
    finally:
        Path(lha_path).unlink(missing_ok=True)


def _decay_tables(lha: str) -> dict[str, tuple[float, dict[tuple[int, int], float]]]:
    """(width, BRs) for top and each Higgs, keyed by particle name."""
    return {name: _parse_decay_block(lha, pdg) for name, pdg in
            (("top", 6), ("h", 25), ("H", 35), ("A", 36), ("Hp", 37))}


def calc_point(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type) -> dict | None:
    """Run CalcPhys for one parameter point. Returns dict of observables or None if invalid."""
    lha = _run_lha(CALC_PHYS, lambda out: [
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb), str(int(yukawa_type)), out,
    ])
    if lha is None:
        return None

    tables = _decay_tables(lha)
    _, br_top = tables["top"]
    w_Hp, br_Hp = tables["Hp"]

    return {
        "width_A": tables["A"][0],
        "width_H": tables["H"][0],
        "width_Hp": w_Hp,
        "br_t_Hpb": br_top.get((37, 5), 0.0),
        "br_Hp_cs": _sum_br(br_Hp, CHARGED_FF_CHANNELS["cs"]),
        "br_Hp_cb": _sum_br(br_Hp, CHARGED_FF_CHANNELS["cb"]),
        "br_Hp_Wh": br_Hp.get((24, 25), 0.0),
        "br_Hp_taunu": _sum_br(br_Hp, CHARGED_FF_CHANNELS["taunu"]),
        **_parse_theory_checks(lha),
    }


def calc_point_full(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type) -> dict | None:
    """Like calc_point but returns all BRs for h, H, A, H+, top."""
    lha = _run_lha(CALC_PHYS, lambda out: [
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb), str(int(yukawa_type)), out,
    ])
    if lha is None:
        return None

    tables = _decay_tables(lha)
    _, br_top = tables["top"]
    br_h, br_H, br_A, br_Hp = (tables[k][1] for k in ("h", "H", "A", "Hp"))
    ff, cff = NEUTRAL_FF_CHANNELS, CHARGED_FF_CHANNELS

    return {
        "GammaH": tables["H"][0], "GammaA": tables["A"][0],
        "Gammah": tables["h"][0], "GammaCh": tables["Hp"][0],
        "GammaTop": tables["top"][0],
        "br_H_ZZ": br_H.get((23, 23), 0.0),
        "br_H_WW": br_H.get((24, -24), 0.0),
        "br_H_tautau": _sum_br(br_H, ff["tautau"]),
        "br_H_gammagamma": br_H.get((22, 22), 0.0),
        "br_H_hh": br_H.get((25, 25), 0.0),
        "br_H_tt": _sum_br(br_H, ff["tt"]),
        "br_H_bb": _sum_br(br_H, ff["bb"]),
        "br_h_ZZ": br_h.get((23, 23), 0.0),
        "br_h_WW": br_h.get((24, -24), 0.0),
        "br_h_tautau": _sum_br(br_h, ff["tautau"]),
        "br_h_gammagamma": br_h.get((22, 22), 0.0),
        "br_h_bb": _sum_br(br_h, ff["bb"]),
        "br_A_tautau": _sum_br(br_A, ff["tautau"]),
        "br_A_tt": _sum_br(br_A, ff["tt"]),
        "br_A_Zh": br_A.get((23, 25), 0.0),
        "br_A_bb": _sum_br(br_A, ff["bb"]),
        "br_A_gammagamma": br_A.get((22, 22), 0.0),
        "br_C_Wh": br_Hp.get((24, 25), 0.0),
        "br_C_tb": _sum_br(br_Hp, cff["tb"]),
        "br_C_cs": _sum_br(br_Hp, cff["cs"]),
        "br_C_cb": _sum_br(br_Hp, cff["cb"]),
        "br_C_taunu": _sum_br(br_Hp, cff["taunu"]),
        "br_t_bC": br_top.get((37, 5), 0.0),
        **_parse_theory_checks(lha),
    }


def calc_point_flavorful(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb,
                         rho_up, rho_down, rho_lepton,
                         rho_up_off=(0, 0, 0), rho_down_off=(0, 0, 0),
                         rho_lepton_off=(0, 0, 0)) -> dict | None:
    """Run CalcFlavorful with per-generation Yukawa rho values.

    rho_up = (rho_u, rho_c, rho_t)          diagonal
    rho_up_off = (rho_uc, rho_ut, rho_ct)   off-diagonal (flavor-violating)
    Same pattern for down and lepton.

    Every fermionic final state is reported, including the flavour-violating
    ones the off-diagonal rho switch on (H -> bs, H+ -> mu nu_tau, ...). The
    br_*_sum columns add up everything recorded for that particle: a value
    below 1 means a channel is open that this wrapper does not name yet.
    """
    lha = _run_lha(CALC_FLAVORFUL, lambda out: [
        str(mh), str(mH), str(mA), str(mHp), str(sba),
        str(l6), str(l7), str(m12_2), str(tb),
        *[str(r) for r in rho_up],
        *[str(r) for r in rho_down],
        *[str(r) for r in rho_lepton],
        out,
        *[str(r) for r in rho_up_off],
        *[str(r) for r in rho_down_off],
        *[str(r) for r in rho_lepton_off],
    ])
    if lha is None:
        return None

    tables = _decay_tables(lha)
    result = {
        "Gammah": tables["h"][0], "GammaH": tables["H"][0],
        "GammaA": tables["A"][0], "GammaCh": tables["Hp"][0],
        "GammaTop": tables["top"][0],
        "br_t_bC": tables["top"][1].get((37, 5), 0.0),
    }

    for tag, particle, bosonic in (("h", "h", H_BOSONIC),
                                   ("H", "H", H_BOSONIC),
                                   ("A", "A", A_BOSONIC),
                                   ("C", "Hp", HP_BOSONIC)):
        brs = tables[particle][1]
        fermionic = CHARGED_FF_CHANNELS if particle == "Hp" else NEUTRAL_FF_CHANNELS
        total = 0.0
        for name, pairs in {**fermionic, **bosonic}.items():
            br = _sum_br(brs, pairs)
            result[f"br_{tag}_{name}"] = br
            total += br
        result[f"br_{tag}_sum"] = total

    result.update(_parse_theory_checks(lha))
    return result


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


def _parse_sushi_block(text: str, block: str) -> dict[int, float]:
    """Entries of one SusHi output block as {entry index: value}."""
    m = re.search(rf"^Block {block}\b.*?$(.*?)(?=^Block |\Z)", text,
                  re.MULTILINE | re.DOTALL)
    if m is None:
        return {}
    entries = {}
    for line in m.group(1).splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].isdigit():
            try:
                entries[int(parts[0])] = float(parts[1])
            except ValueError:
                pass
    return entries


def calc_xsec(mh, mH, mA, mHp, sba, m12_2, tb, yukawa_type, sqrt_s=13600.0) -> dict | None:
    """Run SusHi for h, H, A and return ggF+bbH cross sections in pb.

    Per Higgs and per production mode, returns

        xsec_<X>_<gg|bb>         central value [pb]
        xsec_<X>_<gg|bb>_mcerr   VEGAS integration error [pb]
        xsec_<X>_gg_murdn/_murup signed absolute deviation [pb] from varying
                                 muR over [0.5, 2] x SCALES(1) x m_X

    Scope of the uncertainty, so it is not over-read: it is renormalisation
    scale only, and gluon fusion only. SusHi computes no muR variation for
    bbh (inputoutput.f writes entries 102/103 for ggh alone) and no muF
    variation for either, so this is NOT the 7-point (muR, muF) envelope the
    LHCHWG quotes -- that needs a separate SusHi run per scale pair. The muR
    entries also require muranalytic, which holds for the on-shell bottom
    setup in SUSHI_TEMPLATE (RENORMBOT 1 = 0); they come back as NaN if a
    change to that block switches it off.

    Note the top mass: SusHi uses its own SMINPUTS value (173.3 in
    SUSHI_TEMPLATE) for the production loops, while every branching ratio from
    2HDMC uses MT_POLE = 172.5. Cross sections and BRs are therefore not on a
    common m_t.
    """
    import math
    _require_binary(SUSHI_BIN)
    env = os.environ.copy()
    env["LD_LIBRARY_PATH"] = f"{LHAPDF_PREFIX}/lib:{env.get('LD_LIBRARY_PATH', '')}"
    env["LHAPDF_DATA_PATH"] = str(LHAPDF_PREFIX / "share" / "LHAPDF")

    m12 = math.sqrt(abs(m12_2)) if m12_2 >= 0 else -math.sqrt(abs(m12_2))
    result = {}
    higgs_map = {"h": 11, "H": 12, "A": 21}

    # Everything runs inside a temp dir, cwd included. SusHi needs no files
    # relative to its install (verified), and it writes two things into its cwd
    # that nothing here reads: "2HDMC.out", because its 2HDMC link hardcodes
    # slha=1 in runthdmc.f, and "<outfile>_murdep". With cwd=SUSHI_DIR every
    # parallel worker would race on the same 2HDMC.out inside the source tree.
    with tempfile.TemporaryDirectory(prefix="sushi_") as tmpdir:
        for name, hid in higgs_map.items():
            in_path = str(Path(tmpdir) / f"{name}.in")
            out_path = str(Path(tmpdir) / f"{name}.out")
            with open(in_path, "w") as fin:
                fin.write(SUSHI_TEMPLATE.format(
                    higgs_id=hid, sqrt_s=sqrt_s, yukawa_type=int(yukawa_type),
                    tb=tb, m12=m12, mh=mh, mH=mH, mA=mA, mHp=mHp, sba=sba,
                ))

            try:
                proc = subprocess.run(
                    [str(SUSHI_BIN), in_path, out_path],
                    capture_output=True, text=True, timeout=120,
                    cwd=tmpdir, env=env,
                )
            except subprocess.TimeoutExpired:
                return None
            if proc.returncode != 0 or not Path(out_path).exists():
                return None

            out_text = Path(out_path).read_text()

            # Parse xsec
            for block, key in [("SUSHIggh", "gg"), ("SUSHIbbh", "bb")]:
                entries = _parse_sushi_block(out_text, block)
                result[f"xsec_{name}_{key}"] = entries.get(1, 0.0)
                result[f"xsec_{name}_{key}_mcerr"] = entries.get(101, 0.0)
                if key == "gg":
                    # NaN, not 0.0: "SusHi did not report it" must not read as
                    # "the scale uncertainty is zero".
                    result[f"xsec_{name}_gg_murdn"] = entries.get(102, float("nan"))
                    result[f"xsec_{name}_gg_murup"] = entries.get(103, float("nan"))

    return result
