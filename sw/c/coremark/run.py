"""Build EEMBC CoreMark for BZBZ, run it on the RTL in simulation and print CoreMark/MHz.

    python sw/c/coremark/run.py [--iterations 10]

CoreMark itself is fetched from github.com/eembc/coremark (tag v1.01) into upstream/; only the
port (core_portme.*) lives here. A simulation run is far shorter than the 10 s an official,
reportable CoreMark score needs, so the result is CoreMark/MHz measured, not a certified score.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT / "tests")]
import build  # noqa: E402
import run_tests  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iterations", type=int, default=10)
    a = ap.parse_args()
    up = HERE / "upstream"
    if not (up / "core_main.c").exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "v1.01",
                        "https://github.com/eembc/coremark.git", str(up)], check=True)
    run_tests.find_tools()
    run_tests.BUILD.mkdir(parents=True, exist_ok=True)
    hexfile = run_tests.BUILD / "coremark.hex"
    srcs = [up / f for f in ("core_main.c", "core_list_join.c", "core_matrix.c", "core_state.c", "core_util.c")]
    size = build.build(hexfile, [*srcs, HERE / "core_portme.c"],
                       [f"-I{HERE}", f"-I{up}", f"-DITERATIONS={a.iterations}", "-DPERFORMANCE_RUN=1"])
    vvp = run_tests.build_rtl()
    r = subprocess.run(["vvp", "-n", str(vvp), f"+prog={hexfile}", "+max=200000000"],
                       capture_output=True, text=True, check=True)
    out = r.stdout
    print(out.split("\nSTATUS")[0].strip())
    ticks = int(re.search(r"Total ticks\s*:\s*(\d+)", out).group(1))
    iters = int(re.search(r"Iterations\s*:\s*(\d+)", out).group(1))
    valid = "Correct operation validated" in out and "STATUS halt" in out
    print(f"\n{size} bytes, {iters} iterations in {ticks} cycles: "
          f"{iters * 1e6 / ticks:.3f} CoreMark/MHz ({'CRCs validated' if valid else 'NOT VALIDATED'})")
    sys.exit(0 if valid else 1)


if __name__ == "__main__":
    main()
