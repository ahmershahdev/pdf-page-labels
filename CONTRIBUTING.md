# Contributing to the PDF page label study

## Report a discrepancy

[Open an issue](https://github.com/ahmershahdev/pdf-page-labels/issues/new)
with the release tag, command, Python version, and operating system.
Give the expected and observed results and the smallest example that shows
the difference.

For a measurement question, name the collection, anonymized document key,
and table or CSV field. For example, if a link opens correctly but shows the
wrong number, report the displayed label and destination separately using
a synthetic document. Leave source PDFs, page images, and excerpts out of
reports.

## Check a change

Keep pull requests focused. Explain which result or instruction changes and
how you checked it. Use Python 3.14 from the repository root.

```sh
python -I -B reproduce.py
git diff --exit-code -- study
```

The verifier checks 24 generated TeX files. Keep the archived `study/` files
and reference checksums intact. If a result needs correction, document the
discrepancy so readers can distinguish it from the archived version.

## Working together

Discuss evidence and methods respectfully. Avoid personal remarks, harassment,
and sharing anyone's private information. Send conduct concerns privately to
[support@ahmershah.dev](mailto:support@ahmershah.dev). Use the
[security policy](SECURITY.md) for sensitive technical reports.
