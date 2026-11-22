#!/usr/bin/env python3
"""Generate a 2-page Japanese reading worksheet (hiragana + some katakana)."""

import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

from phrases import DAILY_PHRASES

PAGES = 2
LINES_PER_PAGE = 16


def make_latex():
    needed = PAGES * LINES_PER_PAGE
    if len(DAILY_PHRASES) < needed:
        raise ValueError(f"Need at least {needed} phrases; got {len(DAILY_PHRASES)}")

    chosen = random.sample(DAILY_PHRASES, needed)
    random.shuffle(chosen)
    reading_phrases = [reading for reading, _ in chosen]
    first_page = reading_phrases[:LINES_PER_PAGE]
    second_page = reading_phrases[LINES_PER_PAGE:]

    def page_lines(items):
        return [
            r"\noindent " + text + r"\quad\hrulefill\par\vspace{0.7em}"
            for text in items
        ]

    return "\n".join([
        r"\documentclass[12pt]{article}",
        r"\usepackage[margin=2cm]{geometry}",
        r"\usepackage{xeCJK}",
        r"\setCJKmainfont{IPAexGothic}",
        r"\setlength{\parindent}{0pt}",
        r"\begin{document}",
        *page_lines(first_page),
        r"\newpage",
        *page_lines(second_page),
        r"\end{document}",
        "",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-o", "--output", type=Path, default=Path("reading_test.pdf"),
        help="output PDF path (the LaTeX source is saved alongside it)",
    )
    args = parser.parse_args()
    if args.output.suffix.lower() != ".pdf":
        parser.error("output must have a .pdf extension")

    tex_path = args.output.with_suffix(".tex").resolve()
    pdf_path = args.output.resolve()
    tex_path.write_text(make_latex(), encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory() as build_dir:
            subprocess.run(
                ["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                 f"-output-directory={build_dir}", str(tex_path)],
                check=True,
            )
            shutil.copyfile(Path(build_dir) / tex_path.with_suffix(".pdf").name, pdf_path)
    except FileNotFoundError as error:
        parser.exit(1, f"Could not run XeLaTeX: {error}\n")
    except subprocess.CalledProcessError:
        parser.exit(1, f"XeLaTeX failed; LaTeX source saved to {tex_path}\n")
    print(f"Generated {PAGES} pages with {PAGES * LINES_PER_PAGE} random reading phrases.")
    print(f"Saved {tex_path} and {pdf_path}")


if __name__ == "__main__":
    main()
