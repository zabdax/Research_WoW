"""Baseline-versus-revised table of every manuscript number.

  python papers/gaia-schelling/audit/diff_numbers.py <baseline numbers.tex> <revised numbers.tex> > out.md

Reads the \\newcommand macros written by make_numbers.py in both versions and lists every macro
whose value changed, every macro removed and every macro added.
"""
import re
import sys

PAT = re.compile(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$")


def read(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        m = PAT.match(line.strip())
        if m:
            out[m.group(1)] = m.group(2)
    return out


def clean(v):
    v = v.replace("\\textminus ", "-").replace("{,}", ",").replace("$", "").replace("\\times10^{", "e")
    return re.sub(r"\}$", "", v) if "e" in v else v


def main(a, b):
    A, B = read(a), read(b)
    changed = [k for k in A if k in B and A[k] != B[k]]
    removed = [k for k in A if k not in B]
    added = [k for k in B if k not in A]
    print(f"# Manuscript numbers: baseline vs revised\n\n{len(changed)} changed, {len(removed)} removed, "
          f"{len(added)} added, {sum(1 for k in A if k in B and A[k] == B[k])} unchanged.\n")
    print("## Changed\n\n| Macro | Baseline | Revised |\n|---|---:|---:|")
    for k in changed:
        print(f"| `{k}` | {clean(A[k])} | {clean(B[k])} |")
    print("\n## Removed\n\n" + (", ".join(f"`{k}`" for k in removed) or "none"))
    print("\n## Added\n\n| Macro | Value |\n|---|---:|")
    for k in added:
        print(f"| `{k}` | {clean(B[k])} |")


if __name__ == "__main__":
    main(*sys.argv[1:3])
