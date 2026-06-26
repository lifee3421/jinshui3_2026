* ==============================================================================
* Event-study template for parallel trend and dynamic effects
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

capture drop rel_year rel_*
gen rel_year = year - time if u == 1
replace rel_year = . if rel_year < -4
replace rel_year = . if rel_year > 3

tab rel_year, gen(rel_)

* The generated rel_* order depends on observed support.
* Use coefplot manually after confirming which dummy corresponds to -1.
* Keep this template separate so the main tables remain stable.

reghdfe Provided_Fund rel_* $controls, absorb(stkcd year) vce(cluster stkcd)
est store ES_Provided

outreg2 [ES_Provided] using "$TABLES/Table_10_EventStudy_Template.doc", replace word ///
    tstat bdec(4) tdec(2) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")

