/*******************************************************************************
 Helper shared by the scan front-ends (CalcPhys, CalcFlavorful).
*******************************************************************************/
#ifndef THEORYCHECKS_H
#define THEORYCHECKS_H

#include "THDM.h"
#include <cmath>
#include <cstdio>

/**
 * @brief Appends the theoretical consistency checks to a LesHouches file
 *
 * write_LesHouches() does not record the results of the stability, unitarity
 * and perturbativity checks -- they are only ever printed to the screen. A
 * scan therefore has no way to separate valid points from inconsistent ones.
 * This writes them as a THDMCHECK block appended to the file, so the values
 * travel with the rest of the point.
 *
 * Must be called after write_LesHouches(), which opens and closes the file
 * itself.
 *
 * @param file  Name of the LesHouches file to append to
 * @param model The model the checks are evaluated on
 */
inline void append_theory_checks(const char *file, THDM &model) {
  FILE *out = fopen(file, "a");
  if (out == nullptr)
    return;
  fprintf(out, "Block THDMCHECK  # Theoretical consistency (1 = passed)\n");
  fprintf(out, "     1     %1i   # tree-level vacuum stability\n",
          model.check_stability() ? 1 : 0);
  fprintf(out, "     2     %1i   # tree-level unitarity\n",
          model.check_unitarity(16. * M_PI) ? 1 : 0);
  fprintf(out, "     3     %1i   # perturbativity of the lambda_i\n",
          model.check_perturbativity(4. * M_PI) ? 1 : 0);
  fclose(out);
}

#endif
