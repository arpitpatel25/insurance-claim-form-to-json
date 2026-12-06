"""Pull the data out of a photographed or scanned insurance claim form, with the place on the page for every value.

    pip install "readanydoc[engine]"
    export ANTHROPIC_API_KEY=...
    python claim_form_to_json.py claim-photo.jpg      # prints a table, writes claim-photo.claim.json

Works on phone photos, scans and PDFs. Runs on your own machine; the page goes only to your model provider.
Handwriting, checkboxes and tilted photos are read by a vision model (Claude Haiku 5.5 by default). Every value
comes back with its source (quoted text, box on the page) and a confidence, and a few checks run on the result,
so a claims handler only looks at what is flagged.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

import readanydoc


class ClaimForm(BaseModel):
    claim_number: Optional[str] = None
    policy_number: Optional[str] = None
    claimant_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    date_of_loss: Optional[str] = Field(None, description="as written on the form")
    time_of_loss: Optional[str] = None
    location: Optional[str] = None
    vehicle: Optional[str] = Field(None, description="year, make and model")
    licence_plate: Optional[str] = None
    what_happened: Optional[str] = Field(None, description="the claimant's description, all lines")
    police_report_filed: Optional[bool] = Field(None, description="the ticked box")
    police_report_number: Optional[str] = None
    anyone_injured: Optional[bool] = Field(None, description="the ticked box")
    other_driver_insured: Optional[str] = Field(None, description="Yes, No or Unknown: the ticked box")
    repair_estimate_usd: Optional[float] = None
    repair_shop: Optional[str] = None
    date_signed: Optional[str] = None
    signed: Optional[bool] = Field(None, description="is there a signature")


def parse_date(s):
    for fmt in ("%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d", "%B %d, %Y"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except (ValueError, AttributeError):
            pass
    return None


def checks(c):
    problems = []
    loss, signed = parse_date(c.get("date_of_loss")), parse_date(c.get("date_signed"))
    if not loss:
        problems.append("date of loss missing or unreadable")
    if loss and signed and signed < loss:
        problems.append("signed before the date of loss")
    if c.get("police_report_filed") and not c.get("police_report_number"):
        problems.append("police report ticked but no report number")
    if c.get("anyone_injured"):
        problems.append("injury ticked: route to a bodily-injury handler")
    if c.get("email") and not re.match(r"[^@\s]+@[^@\s]+\.\w+$", c["email"]):
        problems.append("email does not look valid")
    if not c.get("signed"):
        problems.append("no signature")
    return problems


src = Path(sys.argv[1])
out = readanydoc.extract(str(src), schema=ClaimForm)
claim = out.data if isinstance(out.data, dict) else out.data.model_dump()

rows = []
for field, value in claim.items():
    cites = out.citations.get(field) or []
    first = cites[0] if cites else None
    conf = first.confidence if first else None
    rows.append({"field": field, "value": value, "quote": first.content if first else None,
                 "page": first.bbox.page if first and first.bbox else None,
                 "box": [first.bbox.left, first.bbox.top, first.bbox.width, first.bbox.height] if first and first.bbox else None,
                 "confidence": conf})
    flag = "" if conf in ("high", None) or value is None else "  <- check"
    print(f"{field:22} {str(value)[:52]:52} {conf or 'no source':10}{flag}")

problems = checks(claim)
src.with_suffix(".claim.json").write_text(json.dumps({"fields": rows, "checks": problems}, indent=2, ensure_ascii=False))
print("\nchecks:", "; ".join(problems) if problems else "all passed")
print(f"cost ${out.usage.cost_usd:.4f}")
for w in out.warnings:
    print("warning:", w)
