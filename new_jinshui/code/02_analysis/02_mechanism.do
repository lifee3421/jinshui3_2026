* ==============================================================================
* Table 2: mechanism tests
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

capture drop Tax_Arrears Income_Tax_Exp VAT_Burden

gen Tax_Arrears = A002113000 / A001000000
gen Income_Tax_Exp = max(B002100000, 0)
gen VAT_Burden = (C001021000 - Income_Tax_Exp) / B001101000
winsor2 Tax_Arrears VAT_Burden, replace cuts(1 99)

reghdfe Tax_Arrears did $controls, absorb(stkcd year) vce(cluster stkcd)
est store Mech_TaxArrears

reghdfe CASH did $controls, absorb(stkcd year) vce(cluster stkcd)
est store Mech_Cash

outreg2 [Mech_TaxArrears Mech_Cash] ///
    using "$TABLES/Table_02_Mechanism.doc", replace word ///
    tstat bdec(4) tdec(2) ///
    ctitle("Tax_Arrears" "CASH") ///
    keep(did $controls) ///
    addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")

