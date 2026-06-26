* ==============================================================================
* ABS_DA: Modified Jones model and pre-policy grouping
* Main use: micro heterogeneity by ex ante earnings management
* ==============================================================================

use "$PANEL_DTA", clear
xtset stkcd year

tempfile fullpanel absvars
save `fullpanel', replace

capture drop TA A_lag dREV dREC PPE IA TA_A inv_A dREV_A PPE_A IA_A dREV_dREC_A
capture drop ind_year N_obs NDA_jones DA_jones ABS_DA_jones
capture drop NDA_lu DA_lu ABS_DA_lu ABS_DA_jones_pre ABS_DA_lu_pre
capture drop ABS_DA_jones_firm ABS_DA_lu_firm High_ABS_DA_jones Low_ABS_DA_jones
capture drop High_ABS_DA_lu Low_ABS_DA_lu

* Total accruals and Modified Jones inputs.
gen TA    = B002000000 - C001000000
gen A_lag = L.A001000000
gen dREV  = B001101000 - L.B001101000
gen dREC  = A001111000 - L.A001111000
gen PPE   = A001212000

* Lu Jianqiao extension inputs, if available.
capture confirm variable A001218000
if !_rc {
    capture confirm variable A001223000
    if !_rc gen IA = A001218000 + A001223000
}

gen TA_A   = TA / A_lag
gen inv_A  = 1 / A_lag
gen dREV_A = dREV / A_lag
gen PPE_A  = PPE / A_lag
capture gen IA_A = IA / A_lag

drop if missing(TA_A, inv_A, dREV_A, PPE_A, dREC, A_lag)
drop if A_lag <= 0

* Winsorize before cross-sectional estimation.
winsor2 TA_A inv_A dREV_A PPE_A dREC, replace cuts(1 99)
capture winsor2 IA_A, replace cuts(1 99)

gen dREV_dREC_A = (dREV - dREC) / A_lag
drop if missing(dREV_dREC_A)

egen ind_year = group(IndustryCode year)
bysort ind_year: gen N_obs = _N

* Main threshold. Change to 15 for robustness.
local threshold = 10
drop if N_obs < `threshold'

gen NDA_jones = .
gen NDA_lu    = .

levelsof ind_year, local(levels)
quietly foreach i of local levels {
    capture reg TA_A inv_A dREV_A PPE_A if ind_year == `i' & !missing(TA_A, inv_A, dREV_A, PPE_A)
    if _rc == 0 & e(N) >= 4 {
        replace NDA_jones = _b[_cons] + _b[inv_A]*inv_A + _b[dREV_A]*dREV_dREC_A + _b[PPE_A]*PPE_A if ind_year == `i'
    }

    capture confirm variable IA_A
    if !_rc {
        capture reg TA_A inv_A dREV_A PPE_A IA_A if ind_year == `i' & !missing(TA_A, inv_A, dREV_A, PPE_A, IA_A)
        if _rc == 0 & e(N) >= 5 {
            replace NDA_lu = _b[_cons] + _b[inv_A]*inv_A + _b[dREV_A]*dREV_dREC_A + _b[PPE_A]*PPE_A + _b[IA_A]*IA_A if ind_year == `i'
        }
    }
}

gen DA_jones     = TA_A - NDA_jones
gen ABS_DA_jones = abs(DA_jones)

capture gen DA_lu     = TA_A - NDA_lu
capture gen ABS_DA_lu = abs(DA_lu)

winsor2 ABS_DA_jones, replace cuts(1 99)
capture winsor2 ABS_DA_lu, replace cuts(1 99)

* Ex ante grouping: use pre-policy mean, not contemporaneous ABS_DA.
bysort stkcd: egen ABS_DA_jones_pre = mean(ABS_DA_jones) if year <= $ABS_PRE_END
bysort stkcd: egen ABS_DA_jones_firm = max(ABS_DA_jones_pre)

summarize ABS_DA_jones_firm, detail
local med_jones = r(p50)
gen High_ABS_DA_jones = (ABS_DA_jones_firm >  `med_jones') if !missing(ABS_DA_jones_firm)
gen Low_ABS_DA_jones  = (ABS_DA_jones_firm <= `med_jones') if !missing(ABS_DA_jones_firm)

capture bysort stkcd: egen ABS_DA_lu_pre = mean(ABS_DA_lu) if year <= $ABS_PRE_END
capture bysort stkcd: egen ABS_DA_lu_firm = max(ABS_DA_lu_pre)
capture summarize ABS_DA_lu_firm, detail
if !_rc {
    local med_lu = r(p50)
    capture gen High_ABS_DA_lu = (ABS_DA_lu_firm >  `med_lu') if !missing(ABS_DA_lu_firm)
    capture gen Low_ABS_DA_lu  = (ABS_DA_lu_firm <= `med_lu') if !missing(ABS_DA_lu_firm)
}

foreach v in ABS_DA_lu DA_lu ABS_DA_lu_firm High_ABS_DA_lu Low_ABS_DA_lu {
    capture confirm variable `v'
    if _rc gen `v' = .
}

keep stkcd year ABS_DA_jones DA_jones ABS_DA_jones_firm High_ABS_DA_jones Low_ABS_DA_jones ///
    ABS_DA_lu DA_lu ABS_DA_lu_firm High_ABS_DA_lu Low_ABS_DA_lu
save `absvars', replace

use `fullpanel', clear
merge 1:1 stkcd year using `absvars', nogen
keep if inrange(year, $YEAR_MIN, $YEAR_MAX)
save "$PANEL_ABS_DTA", replace
