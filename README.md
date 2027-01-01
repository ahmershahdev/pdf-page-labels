<p align="center">
  <img src="assets/mark.svg" width="112" height="112" alt="A citation pin with quotation marks on a stack of PDF pages">
</p>

<h1 align="center">PDF page labels and citation navigation</h1>

<p align="center">
  Can a link open the right page and still show the wrong number?
</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25797881"><img alt="Zenodo dataset DOI 10.5281/zenodo.25797881" src="https://zenodo.org/badge/DOI/10.5281/zenodo.25797881.svg"></a>
  <a href="https://github.com/ahmershahdev/pdf-page-labels/actions/workflows/reproduce.yml"><img alt="Reproduction checks" src="https://github.com/ahmershahdev/pdf-page-labels/actions/workflows/reproduce.yml/badge.svg"></a>
</p>

<p align="center">
  <a href="https://ahmershah.dev/researches/pdf-page-labels">Study overview</a> ·
  <a href="#reproduce-the-results">Reproduce</a> ·
  <a href="study/README.md#read-the-records">Data dictionary</a> ·
  <a href="https://github.com/ahmershahdev/pdf-page-labels/wiki">Research wiki</a> ·
  <a href="https://github.com/ahmershahdev/pdf-page-labels/releases/tag/v1.0.0">Download v1.0.0</a>
</p>

![Illustrative PDF with two preliminary pages. The fifth physical page has catalog label 3 and printed number 3.](assets/page-labels.svg)

A PDF can have three different ways to identify a page. In the example above,
a reader looking for page 3 needs the fifth page in the file. A loader that
keeps only the file position can still produce a working link.

This repository contains the **derived data and analysis scripts** for
*Page labels and citation navigation in PDF parsers and document loaders*,
a study by [Syed Ahmer Shah](https://orcid.org/0009-0003-8008-8400).
The author submitted the manuscript to *Information and Software Technology*
on December 31, 2026. The [Zenodo DOI](https://doi.org/10.5281/zenodo.25797881)
identifies the public dataset. The manuscript has no published article DOI.

## What changed between the parser and the link?

The study ran **10 interfaces on 300 PDFs** from the NIST Technical Series,
arXiv and GovInfo. The files contained 13,418 pages. Two comparisons
show why a citation test needs separate checks for the displayed number
and the destination.

| NIST comparison | First result | Second result |
| --- | ---: | ---: |
| Exact catalog labels retained across 75 qualifying files | Direct PyMuPDF **5,751 / 5,751** | LangChain PyMuPDFLoader **0 / 5,751** |
| Correct display **and** navigation on eligible pairs | Native metadata **14 / 52** | Extra text check **14 / 52** |
| Verified navigation on those same pairs | Native metadata **42 / 52** | Extra text check **37 / 52** |

The last two rows cover 26 strings on pages with one visible number, each
tested through LangChain PyMuPDFLoader and LlamaIndex PDFReader. The
extra check required a unique whole-page text match before supplying a
label and position. Only 19 NIST documents qualified, below the planned
minimum of 20. The result is descriptive. With equal weight per document,
joint success fell by 21.9 percentage points on arXiv and 34.2 on GovInfo.

> [!IMPORTANT]
> Seven NIST label trees were malformed. That exceeds the prespecified 5%
> threshold for precise prevalence comparisons. The analysis retains those
> cases and all 24 failed interface runs, including one unexplained failure.

The navigation test starts with a **known PDF** and a string unique in its
extracted text. Strings can include captions or scan noise. This test
cannot establish general citation accuracy.
[Read the comparison rules and sensitivity checks](https://github.com/ahmershahdev/pdf-page-labels/wiki/Interpreting-the-results).

## Reproduce the results

Use Python 3.14 and the standard library. After cloning, the analysis runs
offline without installing packages or downloading PDFs.

```sh
git clone https://github.com/ahmershahdev/pdf-page-labels.git
cd pdf-page-labels
python -I -B reproduce.py
```

The command checks the archive manifest, recalculates the primary contrasts,
runs the sensitivity analyses and compares every generated table file with a
reference checksum. Look for this final line after a successful run.

```text
Verified 24 generated TeX files in study/generated/.
```

The manuscript uses 20 files. Four additional tables are available for
inspection. The [reproduction guide](https://github.com/ahmershahdev/pdf-page-labels/wiki/Reproduction)
explains the output and how to diagnose a mismatch.

## Explore the measurements

| File | Unit | Records |
| --- | --- | ---: |
| [Documents](study/derived/documents.csv) | One PDF within a collection | 300 |
| [Interfaces](study/derived/interfaces.csv) | One final run per PDF and interface | 3,000 |
| [Readings](study/derived/readings.csv) | One scheduled page image | 603 |
| [Citations](study/derived/citations.csv) | One anchor, interface and policy | 7,040 |

The [study directory](study/) preserves the files in the Zenodo archive
byte for byte. [Summary data](study/derived/summary.json) include package
versions and failure counts. The [visual review flags](study/derived/visual.json)
support the exclusion checks. Source documents, page images, extracted
passages and private logs are excluded. These files support recalculation
of the comparisons. Repeating extraction and visual review requires
the source material.

## Citation and reuse

> Syed Ahmer Shah (2026). *Page labels and citation navigation in PDF parsers
> and document loaders: Derived measurements and recalculation scripts*
> (Version 1.0.0) [Data set]. Zenodo.
> [10.5281/zenodo.25797881](https://doi.org/10.5281/zenodo.25797881)

Use [CITATION.cff](CITATION.cff) to import the dataset reference.
The measurements and documentation
use CC BY 4.0. The Python scripts use MIT. See the [license terms](LICENSE.md).

For questions or corrections, [open an issue](https://github.com/ahmershahdev/pdf-page-labels/issues/new)
with the release tag, the file or field involved and a minimal example.
Omit private files and source passages. See the [contribution guide](CONTRIBUTING.md)
for reproducible examples and the [security policy](SECURITY.md) for private reports.

## Related research

[Holiday Library Audit · Pakistan](https://github.com/ahmershahdev/holiday-library-audit-pakistan)
compares three calendar libraries with official notices. Both studies ask
when software preserves a value that readers rely on, from the number on a
page to the date of a holiday.

[Truck warning deadlines](https://github.com/ahmershahdev/truck-warning-deadlines)
separates a correct prediction from a warning that reaches a reader in time.
Its [research guide](https://github.com/ahmershahdev/truck-warning-deadlines/wiki)
shows how to check both outcomes from aggregate tables.
