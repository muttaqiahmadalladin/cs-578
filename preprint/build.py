"""Build the named preprint, arXiv source package and optional anonymous preview."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
sources = ['main.tex','appendix.tex','references.bib','icml2027.sty','icml2027.bst',
           'fancyhdr.sty','algorithm.sty','algorithmic.sty','fig-budget.pdf','fig-rank.pdf',
           'fig-threshold.pdf','fig-transitions.pdf','fig-judges.pdf','fig-map.pdf']


def compile_tex(work, blind=False, bib=True):
    cmd = ['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error',
           '-jobname=main', r'\def\blindversion{1}\input{main.tex}' if blind else 'main.tex']
    def run(args):
        result = subprocess.run(args,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if result.returncode:
            sys.exit(result.stdout.decode(errors='replace')[-2500:])
    if bib:
        run(cmd)
        run(['bibtex','main'])
    for _ in range(3):
        run(cmd)
    log = (work/'main.log').read_text(errors='replace')
    for issue in ['undefined references', 'undefined citations', 'Overfull ', 'Missing character:']:
        if issue in log:
            sys.exit('Review LaTeX log for '+issue)
    print(next(line for line in log.splitlines() if 'Output written' in line))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name in sources:
            shutil.copyfile(here/name,root/name)
        compile_tex(root)
        shutil.copyfile(root/'main.pdf',here/'preprint.pdf')
        with zipfile.ZipFile(here/'arxiv-source.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
            for name in sources+['main.bbl']:
                z.write(root/name,name)
        with zipfile.ZipFile(here/'arxiv-source.zip') as z:
            z.extractall(root/'clean')
        # Rebuild from the archived bibliography in an empty directory.
        compile_tex(root/'clean',bib=False)
        if '--blind' in sys.argv:
            compile_tex(root,blind=True)
            shutil.copyfile(root/'main.pdf',here/'icml-blind.pdf')


if __name__=='__main__':
    main()
