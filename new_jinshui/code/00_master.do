* ==============================================================================
* Project: new_jinshui
* Purpose: clean replication pipeline for the Golden Tax III paper
* ==============================================================================

clear all
set more off
version 17

* Set to 1 if you want to start from the existing checked final dta for now.
capture confirm global USE_EXISTING_FINAL
if _rc {
    global USE_EXISTING_FINAL 1
}

do "D:/经济学/jinshui/new_jinshui/code/00_config/00_paths.do"
do "D:/经济学/jinshui/new_jinshui/code/00_config/01_globals.do"

cap log close _all
log using "$LOGS/master_run.log", replace text

if "$USE_EXISTING_FINAL" == "1" {
    do "$CODE/01_build/01_start_from_existing_final.do"
}
else {
    di as error "Raw rebuild is reserved in code/01_build/README.md. Set USE_EXISTING_FINAL=1 until raw merge is fully mapped."
    exit 198
}

do "$CODE/01_build/02_abs_da_pre_groups.do"

do "$CODE/02_analysis/01_baseline_structure.do"
do "$CODE/02_analysis/02_mechanism.do"
do "$CODE/02_analysis/03_micro_heterogeneity.do"
do "$CODE/02_analysis/04_macro_fiscal.do"
do "$CODE/02_analysis/05_robustness.do"
do "$CODE/02_analysis/06_event_study_template.do"

log close

