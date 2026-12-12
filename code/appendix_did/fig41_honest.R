# Figure 41 (fig:h1a-sensitivity): sensitivity of the H1a first-year estimate to departures from parallel trends,
# after Rambachan and Roth (2023), package HonestDiD. Called by fig41_sensitivity.py with the folder that holds the
# event-study estimates (b_<control>.csv: quarters -12..-2 and 1..4, reference -1) and their jackknife covariance
# (V_<control>.csv); writes honest.csv there. Target: the mean of quarters 1 to 4; 95 percent intervals.
# Relative magnitudes: departure as a share of the largest change between two quarters before entry.
# Smoothness: change in the trend per retained step (Q-1 to Q+1 is one step), method C-LF.
suppressMessages(library(HonestDiD))
folder <- commandArgs(trailingOnly = TRUE)[1]
weights <- rep(0.25, 4)
rows <- list()
for (control in c("none", "calendar")) {
  b <- read.csv(file.path(folder, paste0("b_", control, ".csv")))[, 1]
  V <- as.matrix(read.csv(file.path(folder, paste0("V_", control, ".csv"))))
  original <- constructOriginalCS(betahat = b, sigma = V, numPrePeriods = 11, numPostPeriods = 4, l_vec = weights, alpha = 0.05)
  rows[[length(rows) + 1]] <- data.frame(control = control, kind = "original", M = 0, lb = original$lb, ub = original$ub)
  relative <- createSensitivityResults_relativeMagnitudes(betahat = b, sigma = V, numPrePeriods = 11, numPostPeriods = 4,
                                                          l_vec = weights, Mbarvec = c(0.25, 0.5, 0.75, 1), alpha = 0.05)
  rows[[length(rows) + 1]] <- data.frame(control = control, kind = "rm", M = relative$Mbar, lb = relative$lb, ub = relative$ub)
  smooth <- createSensitivityResults(betahat = b, sigma = V, numPrePeriods = 11, numPostPeriods = 4, l_vec = weights,
                                     Mvec = c(0, 0.1, 0.2, 0.3, 0.5, 1), method = "C-LF", alpha = 0.05)
  rows[[length(rows) + 1]] <- data.frame(control = control, kind = "sd", M = smooth$M, lb = smooth$lb, ub = smooth$ub)
}
bounds <- do.call(rbind, rows)
stopifnot(all(is.finite(bounds$lb)), all(is.finite(bounds$ub)), all(bounds$lb <= bounds$ub))
write.csv(bounds, file.path(folder, "honest.csv"), row.names = FALSE)
