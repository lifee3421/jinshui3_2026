* ==============================================================================
* Tables 6-7: fiscal pressure heterogeneity
* ==============================================================================

use "$PANEL_ABS_DTA", clear
xtset stkcd year
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)

reghdfe Provided_Fund c.did##c.Fiscal_Pressure $controls, absorb(stkcd year) vce(cluster stkcd)
est store DDD_Fiscal_Provided

preserve
    keep if SOE == 0 & !missing(Fiscal_Pressure)
    egen p33_fp = pctile(Fiscal_Pressure), p(33.33) by(year)
    egen p67_fp = pctile(Fiscal_Pressure), p(66.67) by(year)
    gen FP_Group = 1 if Fiscal_Pressure <= p33_fp
    replace FP_Group = 2 if Fiscal_Pressure > p33_fp & Fiscal_Pressure <= p67_fp
    replace FP_Group = 3 if Fiscal_Pressure > p67_fp & !missing(Fiscal_Pressure)

    reghdfe Provided_Fund did $controls if FP_Group == 1, absorb(stkcd year) vce(cluster stkcd)
    est store FP_Low
    reghdfe Provided_Fund did $controls if FP_Group == 2, absorb(stkcd year) vce(cluster stkcd)
    est store FP_Med
    reghdfe Provided_Fund did $controls if FP_Group == 3, absorb(stkcd year) vce(cluster stkcd)
    est store FP_High

    outreg2 [DDD_Fiscal_Provided FP_Low FP_Med FP_High] ///
        using "$TABLES/Table_07_FiscalPressure.doc", replace word ///
        tstat bdec(4) tdec(2) ///
        ctitle("DDD" "FP_Low" "FP_Med" "FP_High") ///
        keep(did c.did#c.Fiscal_Pressure) ///
        addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
restore

capture confirm variable Fiscal_Pressure_Self
if !_rc {
    preserve
        keep if SOE == 0 & !missing(Fiscal_Pressure_Self)
        egen p33_self = pctile(Fiscal_Pressure_Self), p(33.33) by(year)
        egen p67_self = pctile(Fiscal_Pressure_Self), p(66.67) by(year)
        gen Self_Group = 1 if Fiscal_Pressure_Self <= p33_self
        replace Self_Group = 2 if Fiscal_Pressure_Self > p33_self & Fiscal_Pressure_Self <= p67_self
        replace Self_Group = 3 if Fiscal_Pressure_Self > p67_self & !missing(Fiscal_Pressure_Self)

        reghdfe Provided_Fund did $controls if Self_Group == 1, absorb(stkcd year) vce(cluster stkcd)
        est store Self_Low
        reghdfe Provided_Fund did $controls if Self_Group == 2, absorb(stkcd year) vce(cluster stkcd)
        est store Self_Med
        reghdfe Provided_Fund did $controls if Self_Group == 3, absorb(stkcd year) vce(cluster stkcd)
        est store Self_High

        outreg2 [Self_Low Self_Med Self_High] ///
            using "$TABLES/Table_08_FiscalSelf_Tercile.doc", replace word ///
            tstat bdec(4) tdec(2) ///
            ctitle("Self_Low" "Self_Med" "Self_High") ///
            keep(did) addtext("Firm FE", "YES", "Year FE", "YES", "Cluster", "Firm")
    restore
}

