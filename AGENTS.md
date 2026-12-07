# Bogura Drive-Test Agent Rules

## Overlap check (mandatory — every report)

**ALWAYS check for overlap issues in EVERY Excel / PPT / Web report before finishing. Set this rule blindly — do not skip.**

1. After building or updating Drop/Fail (or any dense) slides, verify that **Root cause**, **Solution**, and **Key L3** (and any stacked text/boxes) **do not overlap**.
2. Build must call `assert_drop_fail_panel_no_overlap` (in `build_summary_ppt.py`) so overlap **fails the build**.
3. **Also** export Drop/Fail slides to PDF/PNG and visually confirm: text spilling past its box into the next section counts as overlap (shape bounds alone are not enough).
4. Right-panel bands are fixed-budget: clip/truncate content to the band; never let longer RCA grow the Root box into Solution or L3.
5. Same discipline for Excel (no picture over text) and web cards.
6. Spot-check **every** Drop/Fail 1/2 RCA slide (all 9), not only Drop 1.

## Versions

- Excel / PPT / Web stay one version unless the change is explicitly PPT-only (layout) or Excel-only.
- Bump `REPORT` / `SUMMARY_VERSION` on publish.
- Run `validate_xlsx_package.py` on every Excel publish.
