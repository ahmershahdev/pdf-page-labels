# Page labels and citation navigation in PDF parsers and document loaders

Derived measurements and recalculation scripts, version 1.0.0  
Syed Ahmer Shah, Independent Researcher  
[ORCID 0009-0003-8008-8400](https://orcid.org/0009-0003-8008-8400)

## Scope

The study follows page numbers through ten software interfaces. It
distinguishes a PDF catalog label, a page's position in the file, and
the number a reader sees on the page. The three samples contain 100
documents each from the NIST Technical Series, arXiv, and GovInfo.
Together they cover 13,418 pages. The data retain failed runs.

The navigation test starts with a known PDF and a string found once
in its extracted text. Some strings come from captions, covers, or
scan noise. The test measures whether a link opens the intended page
and whether the displayed reference agrees with a visible page number.
It cannot establish the accuracy of citations in general.

This supplement contains derived measurements. It has no source PDFs,
page images, filenames, annotation text, search passages or worker logs.
Use it to recalculate the primary comparisons, examine failures and
recreate the numerical inputs to the article. It cannot verify the
original extraction or visual readings in isolation.

## Recalculate

Extract the derived archive into an empty directory. From that directory
run the following commands with Python 3.14. The scripts use the standard
library. No network access, packages or configuration variables are needed.

```text
python -I -B recalculate.py
python -I -B sensitivity.py
python -I -B make_tables.py
```

The first command computes the catalog contrast and its bounds, then
resamples paired documents for label retention and joint success. It
raises an exception if these results disagree with the reference
calculations. A numerical match cannot lift a suspension of inference.
The second command uses agreement flags from a second set of blinded
readings, holding observed navigation fixed. The last command writes
numeric macros and table rows to `generated/`. Use SHA256SUMS.txt to
check file integrity before recalculating.

## Interpret the comparisons

- H1 compares the prevalence of explicit labels that differ from file
  positions in the NIST and arXiv samples. Seven unresolved NIST catalogs
  exceed the 5% limit. Use the bounds and retain the suspension of
  precise inference.
- H2 compares direct PyMuPDF with LangChain PyMuPDFLoader on eligible
  NIST documents. The contrast averages within-document differences in
  the fraction of labels retained.
- H3 compares the dual policy with the native policy on LangChain
  PyMuPDFLoader and LlamaIndex PDFReader. The native policy uses the
  interface's own metadata. The dual policy checks page identity before
  supplying a label and position. The other two policies isolate physical
  positions and labels. The main contrast averages changes within each
  eligible document, then across documents. Only 19 NIST documents
  qualified, below the minimum of 20. Treat the comparison as descriptive.

## Read the records

All tables are UTF-8. A document number is local to its frame. Ordinal
identifiers are for joining rows and do not give viewer positions.
Binary fields use 1 for true and 0 for false. A blank field means that
the comparison does not apply.

- **documents.csv** contains one row per accepted document. A positive
  `nonidentity` flag requires a valid tree. Check `state` before interpreting
  a zero. A malformed tree is unresolved. The `text_group` field measures
  how many direct PyMuPDF pages yield nonblank text. The `reviewed` flag
  identifies the scheduled image subsample.
- **interfaces.csv** contains one final record per document and path.
  `covered` counts distinct pages assigned the final status `placed`.
  A conflicting or invalid physical field can prevent that status even
  if the extracted text identifies a page. For the separate metadata-free
  association diagnostic, see `evidence` → frame → `placement` → `paths`
  → path → `counts` → `unique_pages` in summary.json. `retained`
  counts exact explicit labels on the valid-tree denominator.
  `physical_correct` counts correct physical metadata. An execution failure
  leaves no recovered pages and remains in the denominator. The outcome
  gives the exception category without its text.
- **readings.csv** describes each scheduled page. `single` identifies a
  unique visible string. `exact` records joint agreement of status and
  applicable string. For single readings, `first_diff` compares the
  confirmed literal with the viewer position and `first_conflict` compares
  it with a valid catalog label. The `extra_` columns repeat these
  comparisons for the additional blinded sessions.
- **citations.csv** identifies an anchor within its document, an extraction
  path and a policy. The field `target` joins to the frame-specific
  inspection order in visual.json. `matches` counts matching units. A unique unit is
  necessary for scoring a successful citation. `c1` records exact display
  agreement where a single visible string exists. `extra_c1` uses the
  alternative transcription. `c2` records verified navigation for every
  anchor. Multiply C1 and C2 only on eligible rows for joint success.
  `failure` describes navigation, `display` gives the rendered type and
  `adapter` describes the dual policy when evaluated.
- **visual.json** lists post hoc exclusions for the visual sensitivity.
  The narrow check omits the `unverifiable` list. The broader one also
  omits the `additional` list of mixed or otherwise doubtful passages.
  Neither list changes the original scores or reference readings.
- **summary.json** provides aggregate cross-checks, acquisition counts,
  resource diagnostics, placement bounds, filter losses, policy-specific
  tallies, repeats and package versions. Proportions are on the unit scale.
  A null interval or rate indicates that no estimate is defined. The
  article expresses rates as percentages and contrasts in percentage points.

## Citation and reuse

Cite this dataset using the version DOI and citation on its Zenodo record.
The original derived measurements and documentation use CC BY 4.0.
The Python scripts use the MIT License. See [LICENSE.md](LICENSE.md) for
the terms. The archive includes neither the manuscript nor the software
that collected the original measurements.
