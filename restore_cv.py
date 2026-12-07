"""Re-insert the cross-validation section, fill it from cv5, restore the reference."""
import pathlib, subprocess, sys

ROOT = pathlib.Path(r"C:\Users\Taha\Documents\jupyter_workspace\PROJET DL")
TEX = ROOT / "paper" / "paper.tex"
SEC = ROOT / "paper" / "_cv_section.tex"

t = TEX.read_text(encoding="utf-8")
if "\\subsection{Cross-validation without the test set}" not in t:
    section = SEC.read_text(encoding="utf-8")
    anchor = "\\section{Discussion}\\label{sec:discussion}"
    assert anchor in t
    t = t.replace(anchor, section + anchor, 1)

    old = """model is evaluated once. One caveat is stated explicitly rather than hidden: because
the v2 descriptor was designed after seeing the round-1 test results, the test set
did influence the representation, even though no test label entered tuning, early
stopping, threshold choice or model selection."""
    new = """model is evaluated once. One caveat is stated explicitly rather than hidden: because
the v2 descriptor was designed after seeing the round-1 test results, the test set
did influence the representation, even though no test label entered tuning, early
stopping, threshold choice or model selection. Section~\\ref{sec:cv} therefore reports
a 5-fold cross-validation on the training file, which never touches the test set."""
    assert old in t, "workflow sentence not found"
    t = t.replace(old, new)
    TEX.write_text(t, encoding="utf-8")
    print("CV section re-inserted and reference restored")
else:
    print("CV section already present")

# fill the table and the paragraph
r = subprocess.run([sys.executable, str(ROOT / "fill_cv.py")], capture_output=True, text=True)
print(r.stdout[-2000:])
if r.returncode != 0:
    print(r.stderr[-2000:])
    sys.exit(1)
print("CV section filled")
