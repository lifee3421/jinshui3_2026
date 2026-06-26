* ==============================================================================
* Paths
* ==============================================================================

global ROOT    "D:/经济学/jinshui/new_jinshui"
global OLDROOT "D:/经济学/jinshui"

global CODE    "$ROOT/code"
global DOCS    "$ROOT/docs"
global DATA    "$ROOT/data"
global RAW     "$OLDROOT/data/raw"
global INTERIM "$ROOT/data/interim"
global PROC    "$ROOT/data/processed"
global FINAL   "$ROOT/data/final"
global OUT     "$ROOT/output"
global TABLES  "$ROOT/output/tables"
global FIGURES "$ROOT/output/figures"
global LOGS    "$ROOT/output/logs"

cap mkdir "$INTERIM"
cap mkdir "$PROC"
cap mkdir "$FINAL"
cap mkdir "$TABLES"
cap mkdir "$FIGURES"
cap mkdir "$LOGS"

global OLD_FINAL_DTA "$OLDROOT/data/final/无敌的dta.dta"
global PANEL_DTA     "$PROC/analysis_panel.dta"
global PANEL_ABS_DTA "$PROC/analysis_panel_with_absda.dta"

