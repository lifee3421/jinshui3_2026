from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from _pipeline_utils import progress_line


HERE = Path(__file__).resolve().parent

STEPS = [
    "00_check_raw_inputs.py",
    "10_build_firm_panel.py",
    "20_merge_city_policy.py",
    "30_construct_variables.py",
    "40_compute_absda.py",
    "50_make_analysis_samples.py",
]


def main() -> None:
    total_start = time.perf_counter()
    print(f"Build pipeline has {len(STEPS)} steps.")
    for idx, step in enumerate(STEPS, start=1):
        step_start = time.perf_counter()
        print("\n" + "=" * 80)
        print(f"Running step {idx}/{len(STEPS)}: {step}")
        print("=" * 80)
        subprocess.run([sys.executable, str(HERE / step)], check=True)
        print(f"Finished {step} in {time.perf_counter() - step_start:.1f}s")
        progress_line("overall build", idx, len(STEPS), total_start)
    print("\n" + "=" * 80)
    print(f"All build steps finished in {time.perf_counter() - total_start:.1f}s")
    print("=" * 80)


if __name__ == "__main__":
    main()
