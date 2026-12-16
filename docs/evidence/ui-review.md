# Disposition

**fix** — The prescribed dark Operate workspace is coherent, readable, and responsive in the supplied desktop and 390 px captures. The core source/snapshot/depth meanings are mostly explicit. Correct the functional and accessibility findings below, then recapture the actual 3D depth view and refresh successful end-to-end evidence before a ship verdict.

# Material findings

1. **P1 — Switching views can disable the 3D depth view.** `frontend/src/features/globe/Visualization.tsx:278` keys Canvas by `p.depth`/reset while the context-loss listener at lines 287–295 sets failure state on its surviving parent. The supplied `depth-1440.png` and `source-status.png` consequently show “WebGL tidak tersedia” after a working globe capture. The implementation owner independently confirmed that intentional Canvas disposal triggers this fallback. Users cannot reliably reach the required depth volume. Separate intentional disposal from genuine context loss and keep camera reset from destroying the active renderer.
2. **P2 — Replay can strand keyboard users on an empty list page.** `frontend/src/app/App.tsx:873` slices using an unclamped `listPage`, while line 906 hides pagination at 100 or fewer visible events. After visiting page 2+ in a larger result set, rewinding to 1–100 visible events leaves an empty list with a nonzero count and no page control. Clamp/reset the effective page whenever the visible result count shrinks, including replay and refresh.
3. **P2 — Map endpoint selection can drift at wider desktop sizes.** `frontend/src/features/globe/Visualization.tsx:188` converts bounding-box percentages directly into viewBox coordinates. `frontend/src/styles/app.css:267` sets width 100% with max-height 420 px, so default SVG aspect-ratio preservation can introduce letterboxing. Pointer coordinates then select another geographic position, increasingly at wide workspace sizes. Transform the pointer through the inverse SVG screen matrix and reject points outside the study rectangle.
4. **P2 — Live source copy contradicts polling behavior.** `frontend/src/app/App.tsx:480` always states “Snapshot tidak diperbarui otomatis,” although live event sets poll at line 208 and replace unlocked snapshots at lines 251–256. Use mode/state-aware copy so a live user can tell when the catalog updates and when replay is frozen.
5. **P2 — Replay time is not intelligible to screen readers.** `frontend/src/app/App.tsx:801` exposes the range value as epoch milliseconds. Its label names the control but does not translate its current value. Add a formatted timestamp and timezone via `aria-valuetext` so keyboard/screen-reader users can scrub to a meaningful time.
6. **P2 — Selected deep-event magnitude misses AA text contrast.** `frontend/src/styles/app.css:436` uses selected background `#183844`; the inline depth color from `App.tsx:882` can be `#9D8DF1`. Their calculated contrast is **4.45:1**. `.magnitude` is 16 px/650 (lines 439–442), so it requires 4.5:1. Adjust the selected background or selected text treatment and verify every depth bin. Body/panel, muted/panel, input, and notice token pairs checked at 14.35, 8.08, 7.36, and 11.13 respectively.

# Evidence reviewed

- `PRODUCT.md`, `DESIGN.md`, `.impeccable/surfaces/workspace.md`, and the adopted implementation brief in `C:/Users/User/Downloads/seismoscope-codex-build-prompt.md`.
- Impeccable `reference/craft-floor.md` at the installed 4.8.0 skill path.
- Every supplied image, opened with `view_image`: `overview-1440.png`, `depth-1440.png`, `source-status.png`, `mobile-fallback-390.png`, and `stale-synthetic-1280.png`.
- `frontend/src/app/App.tsx`, `styles/app.css`, `features/globe/Visualization.tsx`, `features/depth/Section.tsx`, `features/replay/model.ts`, `geometry/earth.ts`, `state/ui.ts`, `state/filters.ts`, `api/client.ts`, and `main.tsx`.
- Existing `frontend/tests/e2e/app.spec.ts` and `selection.spec.ts`; `docs/evidence/design-detector.json` (empty findings array).
- Current `docs/evidence/e2e.json`: timestamp 2026-12-15T04:54:54Z, expected 0 / unexpected 5, connection refused at port 8082. This artifact does not yet substantiate the reported successful suite; the implementation owner is repairing startup and rerunning it.

# Limits of review

This was an independent screenshot-and-source review, with no browser automation or source changes. Static captures establish composition and visible copy, not dynamic usability, actual computed layout, complete contrast coverage, or complete accessibility. The existing demo has 20 events, so its screenshots cannot expose pagination failures. The stale capture is an explicitly synthetic route fixture and is not evidence of a real upstream outage. The supplied depth capture shows fallback, not the 3D depth volume. Screenshots precede the latest buffer/visibility, URL-default, and pagination changes. The performance benchmark was only inspected as supporting context, not independently rerun. Findings cite the source state reviewed before the pending correction batch.

# Required corrections

- Resolve all six findings and retain focused regression evidence for pagination shrink, wide SVG endpoint picking, and view/camera-reset/context-loss behavior.
- Capture the actual WebGL depth volume after an instanced draw, showing the current axes/unit/exaggeration treatment and a selected event; retain a separately identified fallback capture.
- Recheck the corrected source copy and formatted slider value in live and snapshot states; verify all selected magnitude color pairs meet AA.
- Replace the failed end-to-end artifact with the successful final run. Return the correction batch and actual depth capture for a follow-up finish verdict.
