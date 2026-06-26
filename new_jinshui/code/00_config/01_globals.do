* ==============================================================================
* Global settings, variable lists, and sample window
* ==============================================================================

global YEAR_MIN 2010
global YEAR_MAX 2018
global ABS_PRE_END 2015

global controls SIZE LEV ROA GROWTH MB AGE TOP1 MSALARY MSH BIG4 Ln_Pgdp Fin_Dev Gov_Intervene Ind_Struct
global controls_nobig4 SIZE LEV ROA GROWTH MB AGE TOP1 MSALARY MSH Ln_Pgdp Fin_Dev Gov_Intervene Ind_Struct

global y_main Provided_Fund
global y_net  Net_TC
global y_occ  Occupied_Fund

cap which reghdfe
if _rc {
    di as error "Package reghdfe is required. Run: ssc install reghdfe"
}

cap which outreg2
if _rc {
    di as error "Package outreg2 is required. Run: ssc install outreg2"
}

cap which winsor2
if _rc {
    di as error "Package winsor2 is required. Run: ssc install winsor2"
}

