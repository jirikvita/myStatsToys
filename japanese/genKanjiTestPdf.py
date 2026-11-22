#!/usr/bin/env python3
"""Generate kanji worksheets with multiple randomized practice sections."""

import argparse
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

from phrases import DAILY_PHRASES
from romanji_kanji_dataDict import japanese, romanji

APPENDED_PAGES = 2
LINES_PER_PAGE = 16


def make_latex():
    missing = sorted(set(romanji) - set(japanese))
    if missing:
        raise ValueError(f"Missing romaji mappings: {', '.join(missing)}")

    needed = APPENDED_PAGES * LINES_PER_PAGE
    if len(DAILY_PHRASES) < needed:
        raise ValueError(f"Need at least {needed} phrases; got {len(DAILY_PHRASES)}")

    vocab_words = list(dict.fromkeys(romanji))
    random.shuffle(vocab_words)
    vocab_lines = [
        r"\noindent " + japanese[word][0] + r"\quad\hrulefill\quad "
        + "（" + japanese[word][1] + "）" + r"\par\vspace{0.7em}"
        for word in vocab_words
    ]

    phrase_practice_lines = list(DAILY_PHRASES)
    random.shuffle(phrase_practice_lines)
    phrase_lines = [
        r"\noindent " + kanji + r"\quad\hrulefill\quad "
        + "（" + reading + "）" + r"\par\vspace{0.7em}"
        for reading, kanji in phrase_practice_lines
    ]

    chosen = random.sample(DAILY_PHRASES, needed)
    random.shuffle(chosen)
    kanji_phrases = [kanji for _, kanji in chosen]
    first_page = kanji_phrases[:LINES_PER_PAGE]
    second_page = kanji_phrases[LINES_PER_PAGE:]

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
        r"% romaji-based single-kanji/word lines (restored)",
        *vocab_lines,
        r"\newpage",
        r"% daily phrase practice lines (kept)",
        *phrase_lines,
        r"\newpage",
        r"% appended daily phrases page 1",
        *page_lines(first_page),
        r"\newpage",
        r"% appended daily phrases page 2",
        *page_lines(second_page),
        r"\end{document}",
        "",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-o", "--output", type=Path, default=Path("kanji_test.pdf"),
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
    print(f"Generated {len(set(romanji))} restored romaji-based practice lines.")
    print(f"Generated {len(DAILY_PHRASES)} daily phrase practice lines.")
    print(f"Appended {APPENDED_PAGES} pages with {APPENDED_PAGES * LINES_PER_PAGE} random kanji phrases.")
    print(f"Saved {tex_path} and {pdf_path}")


if __name__ == "__main__":
    main()
