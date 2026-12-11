# Insurance claim form (photo or scan) to JSON, with the place on the page for every value

`claim_form_to_json.py` reads a photographed, scanned or PDF claim form, including the handwriting and the ticked
boxes, and writes JSON with the quoted text, the box on the page and a confidence for each value. Then it runs a few
checks (dates in order, report number present when a police report is ticked, signature, injury routing), so a
handler only looks at what is flagged.

It uses [ReadAnyDoc](https://github.com/arpitpatel25/ReadAnyDoc), an open-source (Apache-2.0) document parser that
runs on your own machine with your own Anthropic key (Claude Haiku 5.5 by default).

```bash
pip install "readanydoc[engine]" pydantic
export ANTHROPIC_API_KEY=...
python claim_form_to_json.py claim-photo.jpg
```

On a made-up auto claim form, photographed at a slight angle with handwritten answers (`claim-photo.jpg`):

```
claim_number           NWM-24-118306                                        high
policy_number          PA-4471-0923                                         high
claimant_name          Maria L. Okafor                                      high
date_of_loss           11/28/2026                                           high
licence_plate          TX KDR-4819                                          high
police_report_filed    True                                                 no source
police_report_number   APD 26-1183392                                       high
anyone_injured         False                                                no source
repair_estimate_usd    3870.0                                               high
...
checks: all passed
cost $0.0030
```

All 19 values were right, including both handwritten lines of "what happened". The 15 written values each came
with their quote and box. The four answers read from ticked boxes (`police_report_filed`, `anyone_injured`,
`other_driver_insured`, `signed`) come back without a box, so check those against the photo if they matter.

Change the `ClaimForm` fields to match your own form; the descriptions tell the model what to look for.

Related: [contract key terms with a source for every value](https://gist.github.com/arpitpatel25/ea5f0051aaced483a62077cf681797c6),
[invoice to JSON](https://github.com/arpitpatel25/invoice-to-json-with-citations),
[bank statement to CSV](https://github.com/arpitpatel25/bank-statement-to-csv).

Guides: [OCR for scanned documents and handwriting](https://readanydoc.com/docs/use-cases/scanned-documents/),
[show where an extracted value came from on the page](https://readanydoc.com/docs/use-cases/show-source-on-page/),
[the Extract guide](https://readanydoc.com/docs/guides/extract/).

