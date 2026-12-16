# Disposition

**ship — correction-batch scope.** All six material findings from `ui-review.md` are resolved in the source and evidence reviewed. The previously missing actual 3D depth capture is present, and successful offline end-to-end evidence replaces the failed artifact. This verdict closes that review batch; it is not a new audit of the whole implementation.

# Material findings

| Finding | Score | Correction and evidence |
| --- | --- | --- |
| 1. View/reset disposal incorrectly triggered fallback | **resolved** | `frontend/src/app/App.tsx:773` keys the complete Visualization parent per view. `features/globe/Visualization.tsx:285` no longer keys Canvas by view/reset; lines 351–363 reset the active OrbitControls camera and target. The temporary capability-probe context is released at line 56. Refreshed `depth-1440.png` and `source-status.png` visibly show the actual 3D volume, zero-depth plane, unit/exaggeration copy, marker, and SVG section. The main E2E test asserts depth Canvas visibility, no fallback notice, and Canvas survival after camera reset. |
| 2. Replay stranded an out-of-range list page | **resolved** | `frontend/src/app/App.tsx:318` derives the last available page; line 319 clamps the effective page immediately and lines 320–322 synchronize stored state. Rendering and controls use that effective page. Passing `pagination.spec.ts` provides 201 explicitly synthetic events, visits page 2, scrubs to 100 visible events, and confirms 100 usable list rows with pagination removed. |
| 3. Letterboxing distorted endpoint picks | **resolved** | `frontend/src/features/globe/Visualization.tsx:192` obtains the SVG screen matrix and line 197 transforms the pointer through its inverse before converting coordinates. Existing `pick`/`validateTransect` validation rejects endpoints outside the study region. Passing `map.spec.ts` exercises the 1800 px layout and verifies the intended 106°E, −6° endpoint within CSS-pixel quantization. |
| 4. Live source copy contradicted polling | **resolved** | `frontend/src/app/App.tsx:486` now distinguishes demo snapshots, frozen live replay, and unlocked live data checked every 30 seconds. The snapshot sentence remains appropriate in the refreshed demo source-status image. The live branches were verified in source. |
| 5. Replay slider exposed only epoch milliseconds | **resolved** | `frontend/src/app/App.tsx:814` now supplies formatted `aria-valuetext` with the selected timezone, plus a meaningful pre-data state. This closes the current-value semantics issue without changing the underlying timestamp value. |
| 6. Selected deep-event magnitude failed AA contrast | **resolved** | `frontend/src/styles/app.css:437` darkens the selected background to `#16343e`. Recalculated sRGB contrast against the five existing depth colors is negative 5.628:1, shallow 7.846:1, intermediate 6.074:1, deep 4.711:1, and unknown 5.920:1. Every selected magnitude label now exceeds 4.5:1. |

# Evidence reviewed

- Current corrected branches in `frontend/src/app/App.tsx`, `frontend/src/features/globe/Visualization.tsx`, and `frontend/src/styles/app.css`.
- All five refreshed screenshots, individually inspected using `view_image`: `overview-1440.png`, `depth-1440.png`, `source-status.png`, `mobile-fallback-390.png`, and `stale-synthetic-1280.png`.
- `frontend/tests/e2e/app.spec.ts`, `selection.spec.ts`, `map.spec.ts`, and `pagination.spec.ts`.
- `docs/evidence/offline-e2e-output.txt`: **7 passed (5.1 s)**.
- `docs/evidence/offline-e2e.json` and current `docs/evidence/e2e.json`: start `2026-12-15T05:01:43.048Z`, expected 7, unexpected 0, skipped 0, flaky 0, duration 5089.464 ms. These artifacts now agree.
- Direct contrast calculation from the exact corrected CSS background and all five depth palette values.

# Limits of review

This follow-up checked only the six previously reported findings and their refreshed evidence. No browser automation or application-source edits were performed by this reviewer. Runtime assertions rely on the saved successful test results, supported by reading their test implementations and inspecting actual screenshots. The live source-copy branches and screen-reader value semantics were verified in source rather than an independent live-mode or assistive-technology session. Contrast ratios were calculated from CSS tokens. Synthetic stale and pagination fixtures remain test evidence, not real source incidents or real earthquake records. The reported Docker/API egress arrangement was outside this correction-batch review.

# Required corrections

**None for these six findings.** Keep the regression tests and the refreshed 3D depth, fallback, and successful offline E2E evidence with the acceptance record. The original `ui-review.md` remains the initial findings record; this verdict supersedes its fix disposition for this batch.
