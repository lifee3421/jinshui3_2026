* ==============================================================================
* Start from the existing checked final dta and create a clean analysis panel
* ==============================================================================

use "$OLD_FINAL_DTA", clear

capture destring stkcd, replace
xtset stkcd year

* Keep one extra lag-support year if it exists.
* 2009 is useful for constructing 2010 ABS_DA, but final regressions still use 2010-2018.
keep if inrange(year, $YEAR_MIN - 1, $YEAR_MAX)

* Construct fiscal self-pressure if source fields exist.
capture confirm variable Fiscal_Pressure_Self
if _rc {
    capture confirm variable 一般公共预算支出万元
    if !_rc {
        gen Fiscal_Pressure_Self = (一般公共预算支出万元 - 一般公共预算收入万元) / 地区生产总值万元
    }
}

* Standardize Lerner variable name if needed.
capture confirm variable Lerner
if _rc {
    capture confirm variable 企业勒纳指数
    if !_rc rename 企业勒纳指数 Lerner
}

* Basic sanity checks.
isid stkcd year, sort
order stkcd year did time treated t u Net_TC Occupied_Fund Provided_Fund, first

save "$PANEL_DTA", replace
