#include "THDM.h"
#include "DecayTable.h"
#include "TheoryChecks.h"
#include <cstdlib>
#include <iostream>

using namespace std;

int main(int argc, char *argv[]) {

  if (argc < 20) {
    cout << "Usage: ./CalcFlavorful mh mH mA mHp sin(beta-alpha) lambda_6 "
            "lambda_7 m_12^2 tan_beta "
            "rho_u rho_c rho_t rho_d rho_s rho_b rho_e rho_mu rho_tau "
            "output_filename "
            "[rho_uc rho_ut rho_ct rho_ds rho_db rho_sb rho_emu rho_etau rho_mutau]\n";
    cout << "Set TWOHDMC_QUIET=1 to suppress all screen output (the LesHouches "
            "file is still written).\n";
    return -1;
  }

  const bool quiet = (getenv("TWOHDMC_QUIET") != nullptr);

  double mh_in = atof(argv[1]);
  double mH_in = atof(argv[2]);
  double mA_in = atof(argv[3]);
  double mHp_in = atof(argv[4]);
  double sba_in = atof(argv[5]);
  double l6_in = atof(argv[6]);
  double l7_in = atof(argv[7]);
  double m12_2_in = atof(argv[8]);
  double tb_in = atof(argv[9]);

  double rho_u = atof(argv[10]);
  double rho_c = atof(argv[11]);
  double rho_t = atof(argv[12]);
  double rho_d = atof(argv[13]);
  double rho_s = atof(argv[14]);
  double rho_b = atof(argv[15]);
  double rho_e = atof(argv[16]);
  double rho_mu = atof(argv[17]);
  double rho_tau = atof(argv[18]);

  char *file = argv[19];

  // Off-diagonal (optional)
  double rho_uc = 0, rho_ut = 0, rho_ct = 0;
  double rho_ds = 0, rho_db = 0, rho_sb = 0;
  double rho_emu = 0, rho_etau = 0, rho_mutau = 0;

  if (argc >= 29) {
    rho_uc = atof(argv[20]);
    rho_ut = atof(argv[21]);
    rho_ct = atof(argv[22]);
    rho_ds = atof(argv[23]);
    rho_db = atof(argv[24]);
    rho_sb = atof(argv[25]);
    rho_emu = atof(argv[26]);
    rho_etau = atof(argv[27]);
    rho_mutau = atof(argv[28]);
  }

  THDM model;
  SM sm;
  model.set_SM(sm);

  bool pset = model.set_param_phys(mh_in, mH_in, mA_in, mHp_in, sba_in,
                                   l6_in, l7_in, m12_2_in, tb_in);
  if (!pset) {
    cerr << "Invalid parameters\n";
    return -1;
  }

  model.set_yukawas_up(rho_u, rho_c, rho_t, rho_uc, rho_ut, rho_ct);
  model.set_yukawas_down(rho_d, rho_s, rho_b, rho_ds, rho_db, rho_sb);
  model.set_yukawas_lepton(rho_e, rho_mu, rho_tau, rho_emu, rho_etau, rho_mutau);

  model.write_LesHouches(file, true, true, true, nullptr);
  append_theory_checks(file, model);

  // Skipped when quiet, since this rebuilds the full decay table that
  // write_LesHouches has just evaluated.
  if (!quiet) {
    DecayTable table(model);
    table.print_decays(1);
    table.print_decays(2);
    table.print_decays(3);
    table.print_decays(4);
  }

  return 0;
}
