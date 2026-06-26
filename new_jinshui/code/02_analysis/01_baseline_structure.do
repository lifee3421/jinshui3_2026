* ==============================================================================
* Table 1: baseline and commercial-credit structure
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

reghdfe Net_TC did $controls, absorb(stkcd year) vce(cluster stkcd)
est store Baseline_Net

reghdfe Occupied_Fund did $controls, absorb(stkcd year) vce(cluster stkcd)
est store Structure_Occupied

reghdfe Provided_Fund did $controls, absorb(stkcd year) vce(cluster stkcd)
est store Structure_Provided

outreg2 [Baseline_Net Structure_Occupied Structure_Provided] ///
    using "$TABLES/Table_01_Baseline_Structure.doc", replace word ///
    tstat bdec(4) tdec(2) ///
    ctitle("Net_TC" "Occupied_Fund" "Provided_Fund") ///
    keep(did $controls) ///
    addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")

