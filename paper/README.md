# IEEE Conference Paper Package

This folder contains a ready-to-edit IEEE conference manuscript for this project.

## Files
- `ieee_conference_paper.tex`: Main IEEE paper draft
- `references.bib`: Starter bibliography
- `figures/`: Place architecture or UI figures here

## Use in Overleaf (recommended)
1. Create a new Overleaf project.
2. Upload everything in this `paper/` folder.
3. Set the main file to `ieee_conference_paper.tex`.
4. Replace author metadata and fill TBD metrics/tables.

## Build locally (TeX Live / MiKTeX)
Run in this folder:

```powershell
.\build.ps1
```

Manual sequence (if preferred):

```powershell
pdflatex ieee_conference_paper.tex
bibtex ieee_conference_paper
pdflatex ieee_conference_paper.tex
pdflatex ieee_conference_paper.tex
```

If `pdflatex` is not recognized in your current PowerShell session after installing MiKTeX, open a new terminal and retry.

## Suggested next edits
1. Add your final title, authors, affiliation, and email.
2. Add at least one architecture figure in `figures/` and include it with `\includegraphics`.
3. Replace evaluation placeholders with real results from your tests and user study.
4. Tighten citations to conference-relevant prior work in HCI, NLP assistants, and amateur radio software.

## Second-pass upgrades already applied
1. Added stronger IEEE-style related-work citations.
2. Added a high-level architecture figure block in the manuscript.
3. Added preliminary quantitative results:
	- 31/31 automated tests passed
	- Local latency benchmark over 1,600 queries (median/p95/p99)
4. Added Threats to Validity subsection for reviewer expectations.

## Final venue targeting checklist
1. Download your exact target conference author kit and replace local IEEE template files if needed.
2. Match page limits and anonymization/blind-review rules.
3. Replace remaining TBD items with user-study or comparative baseline data.
4. Verify every citation is complete and formatted as required by the CFP.

## IEEE formatting note
If your target conference provides an official source package, keep this content and replace only the template files (class/style files) from that package, then recompile.
