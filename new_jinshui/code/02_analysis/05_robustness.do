* ==============================================================================
* Robustness tests
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

capture drop Occupied_Sales Provided_Sales Net_TC_Sales AP_TA AR_TA Net_TC_Strict

replace B001101000 = . if B001101000 <= 0

gen Occupied_Sales = (A002108000 + A002107000 + A002109000 + A002128000) / B001101000
gen Provided_Sales = (A001111000 + A001112000) / B001101000
gen Net_TC_Sales   = Occupied_Sales - Provided_Sales

gen AP_TA = A002108000 / A001000000
gen AR_TA = A001111000 / A001000000
gen Net_TC_Strict = AP_TA - AR_TA

winsor2 Occupied_Sales Provided_Sales Net_TC_Sales AP_TA AR_TA Net_TC_Strict, replace cuts(1 99)

reghdfe Provided_Sales did $controls if SOE == 0, absorb(stkcd year) vce(cluster stkcd)
est store Rob_Provided_Sales

reghdfe AR_TA did $controls if SOE == 0, absorb(stkcd year) vce(cluster stkcd)
est store Rob_AR_TA

reghdfe Net_TC_Strict did $controls if SOE == 0, absorb(stkcd year) vce(cluster stkcd)
est store Rob_Net_Strict

outreg2 [Rob_Provided_Sales Rob_AR_TA Rob_Net_Strict] ///
    using "$TABLES/Table_09_Robustness_Y.doc", replace word ///
    tstat bdec(4) tdec(2) ///
    ctitle("Provided/Sales" "AR/TA" "Net_Strict") ///
    keep(did $controls) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")

