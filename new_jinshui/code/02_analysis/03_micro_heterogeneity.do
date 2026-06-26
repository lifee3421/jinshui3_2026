* ==============================================================================
* Tables 3-5: micro heterogeneity
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

* ------------------------------------------------------------------------------
* Table 3: ownership
* ------------------------------------------------------------------------------
reghdfe Occupied_Fund did $controls if SOE == 1, absorb(stkcd year) vce(cluster stkcd)
est store SOE_Occ
reghdfe Provided_Fund did $controls if SOE == 1, absorb(stkcd year) vce(cluster stkcd)
est store SOE_Pro
reghdfe Occupied_Fund did $controls if SOE == 0, absorb(stkcd year) vce(cluster stkcd)
est store NonSOE_Occ
reghdfe Provided_Fund did $controls if SOE == 0, absorb(stkcd year) vce(cluster stkcd)
est store NonSOE_Pro

outreg2 [SOE_Occ SOE_Pro NonSOE_Occ NonSOE_Pro] ///
    using "$TABLES/Table_03_Ownership.doc", replace word ///
    tstat bdec(4) tdec(2) ///
    ctitle("SOE_Occ" "SOE_Pro" "NonSOE_Occ" "NonSOE_Pro") ///
    keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")

* ------------------------------------------------------------------------------
* Table 4: ex ante earnings management
* High ABS_DA means stronger ex ante reliance on accounting flexibility.
* ------------------------------------------------------------------------------
reghdfe Provided_Fund did $controls_nobig4 if SOE == 0 & High_ABS_DA_jones == 1, absorb(stkcd year) vce(cluster stkcd)
est store Jones_High
reghdfe Provided_Fund did $controls_nobig4 if SOE == 0 & Low_ABS_DA_jones == 1, absorb(stkcd year) vce(cluster stkcd)
est store Jones_Low

capture confirm variable High_ABS_DA_lu
if !_rc {
    reghdfe Provided_Fund did $controls_nobig4 if SOE == 0 & High_ABS_DA_lu == 1, absorb(stkcd year) vce(cluster stkcd)
    est store Lu_High
    reghdfe Provided_Fund did $controls_nobig4 if SOE == 0 & Low_ABS_DA_lu == 1, absorb(stkcd year) vce(cluster stkcd)
    est store Lu_Low

    outreg2 [Jones_High Jones_Low Lu_High Lu_Low] ///
        using "$TABLES/Table_04_ABSDA_Heterogeneity.doc", replace word ///
        tstat bdec(4) tdec(2) ///
        ctitle("Jones_High" "Jones_Low" "Lu_High" "Lu_Low") ///
        keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
}
else {
    outreg2 [Jones_High Jones_Low] ///
        using "$TABLES/Table_04_ABSDA_Heterogeneity.doc", replace word ///
        tstat bdec(4) tdec(2) ///
        ctitle("Jones_High" "Jones_Low") ///
        keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
}

* ------------------------------------------------------------------------------
* Table 5: tax burden and market power
* ------------------------------------------------------------------------------
preserve
    drop if missing(Tax_Burden)
    egen med_tax = median(Tax_Burden), by(year)
    gen High_Tax = (Tax_Burden >= med_tax)

    reghdfe Provided_Fund did $controls if High_Tax == 1, absorb(stkcd year) vce(cluster stkcd)
    est store HighTax
    reghdfe Provided_Fund did $controls if High_Tax == 0, absorb(stkcd year) vce(cluster stkcd)
    est store LowTax

    outreg2 [HighTax LowTax] using "$TABLES/Table_05_TaxBurden_Group.doc", replace word ///
        tstat bdec(4) tdec(2) ctitle("High_Tax" "Low_Tax") ///
        keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
restore

preserve
    keep if SOE == 0 & !missing(Lerner)
    egen p33_lerner = pctile(Lerner), p(33.33) by(year)
    egen p67_lerner = pctile(Lerner), p(66.67) by(year)
    gen Power_Group = 1 if Lerner <= p33_lerner
    replace Power_Group = 2 if Lerner > p33_lerner & Lerner <= p67_lerner
    replace Power_Group = 3 if Lerner > p67_lerner & !missing(Lerner)

    reghdfe Provided_Fund did $controls if Power_Group == 1, absorb(stkcd year) vce(cluster stkcd)
    est store Power_Low
    reghdfe Provided_Fund did $controls if Power_Group == 2, absorb(stkcd year) vce(cluster stkcd)
    est store Power_Med
    reghdfe Provided_Fund did $controls if Power_Group == 3, absorb(stkcd year) vce(cluster stkcd)
    est store Power_High

    outreg2 [Power_Low Power_Med Power_High] using "$TABLES/Table_06_Lerner_Tercile.doc", replace word ///
        tstat bdec(4) tdec(2) ctitle("Low_Power" "Med_Power" "High_Power") ///
        keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
restore

