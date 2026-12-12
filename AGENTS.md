# Bogura Drive-Test Agent Rules

## Overlap check (mandatory — every report)

**ALWAYS check for overlap issues in EVERY Excel / PPT / Web report before finishing. Set this rule blindly — do not skip.**

1. After building or updating Drop/Fail (or any dense) slides, verify that **Root cause**, **Solution**, and **Key L3** (and any stacked text/boxes) **do not overlap**.
2. Build must call `assert_drop_fail_panel_no_overlap` (in `build_summary_ppt.py`) so overlap **fails the build**.
3. **Also** export Drop/Fail slides to PDF/PNG and visually confirm: text spilling past its box into the next section counts as overlap (shape bounds alone are not enough).
4. Drop/Fail layout: **Drop/fail side UP** (under title); **full Root cause under chart|map**; right panel = When / Solution / Key L3 only.
5. **Never ellipsis-truncate Solution, Root, or L3** (`…` / `...`). Finish every sentence. If it does not fit, add another slide. Drop/Fail L3 is **A party left, B party right, one shared time order**, small font so each message fits on one row. Slide count is adaptive.
6. Do **not** leave bare `YES` tokens in Root (write full sentences: “HO to GSM completed…”, “Dropped AFTER call already on GSM…”).
7. Right-panel bands must not overlap; Root lives in the left under-map band. Full Solution + full Root also on the dedicated full-text slide.
8. Same discipline for Excel (full Root Cause + full Solution text; no picture over text) and web cards.
9. Spot-check **every** Drop/Fail RCA slide set (all 9), not only Drop 1.

## Versions

- Excel / PPT / Web stay one version unless the change is explicitly PPT-only (layout) or Excel-only.
- Bump `REPORT` / `SUMMARY_VERSION` on publish.
- Run `validate_xlsx_package.py` on every Excel publish.
