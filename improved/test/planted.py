"""Planted errors: each must make at least one test fail. python3 test/planted.py <made-up inputs> [<out folder>]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_all  # noqa: E402

PLANTS = {
    "T1 PIAAC weights dropped": {"use_weights": False},
    "T2 terciles per country, not pooled": {"tercile_method": "per_country"},
    "T3 scaling over all cells, excluded occupations too": {"scale_over": "all"},
    "T4 valid skips of G_Q05 left missing": {"ict_skip_as_never": False},
    "T5 ten applications, not nine": {"applications_excluded": []},
    "T6 classical s.e., not HC1": {"se_type": "classical"},
    "T7 growth in log points, not percent change": {"growth": "log"},
}


def main(inp, out_dir):
    lines, ok_all = [], True
    for name, ov in PLANTS.items():
        res = test_all.run_tests(inp, ov)
        failed = [r[0] for r in res if not r[3]]
        caught = bool(failed)
        ok_all &= caught
        lines.append(f"{'CAUGHT' if caught else 'MISSED'}  {name}: {len(failed)} test(s) failed: {'; '.join(failed)[:300]}")
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, "planted.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return ok_all


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out") else 1)
