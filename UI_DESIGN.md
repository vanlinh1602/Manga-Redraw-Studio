# Manga Redraw Studio — UI/UX Specification

**Version:** 0.2 · **Status:** Proposal for implementation, not production acceptance  
**Platform:** Windows desktop, PySide6 · **Language:** Vietnamese  
**Reference:** `PRD.md` (product requirements), `AGENTS.md` (repository rules), `Manga_Redraw_Studio_UI.html` (visual/interaction prototype).

**Product update 04/12/2026:** The inspector includes a compact “Mark trên trang” list derived from the page mask. Users check one or more marks for selective Clean and select a row to inspect its location or RAW/result comparison. The main Clean action processes all marks when none are checked. Preserve valid results of unchanged marks and keep unprocessed pixels RAW. See [ADR-0008](docs/adr/0008-selective-mark-clean.md) for grouping, compatibility and current limitations. This updates the prototype's region-management interaction without restoring manual region management or mandatory result review.

## 1. Design objective

Create a compact, professional image-editing workspace inspired by Photoshop, Krita and Affinity Photo interaction patterns; do not copy their brand or assets. Editing tools use recognizable outline icons rather than persistent text labels. The canvas is the dominant surface; no oversized hero panels, giant cards, permanent AI chat, or repeated buttons. Keep small text labels where they communicate essential values, filenames, statuses, error messages or model names. Vietnamese tooltips and accessible names are mandatory for every icon-only action.

Dark graphite is the proposed default (not a locked product decision). A single muted green accent identifies active tools, key actions and accepted results. Mask overlay is pink/red, warning amber, error red. Never use color as the sole status indicator. Light theme may be added later through tokens.

## 2. Desktop workspace

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Logo · Manga Redraw Studio          Tên dự án          ⚙            │ 44
├──────────────────────────────────────────────────────────────────────┤
│ Open Save │ Undo Redo │ Context options │ Detect Redraw Queue Export │ 48
├──────┬────────────┬─────────────────────────────────────┬───────────┤
│      │ Pages      │ 002.png · W×H           View / Zoom │ Inspector │
│ V M  │ 001        ├─────────────────────────────────────┤ Model     │
│ L B  │ 002        │                                     │ Regions   │
│ E    │ 003        │           IMAGE CANVAS              │ RAW LOCK  │
│ ─    │ 004        │             + mask                  │ Jobs      │
│ H Z  │            │                                     │           │
│ ─    │            │                                     │           │
│ K C  │            │                                     │           │
│      │            │                                     │           │
│ ☷ ▥ F│            │                                     │           │
├──────┴────────────┴─────────────────────────────────────┴───────────┤
│ RAW LOCK    Current tool / progress / coordinates     GPU / VRAM   │ 28
└──────────────────────────────────────────────────────────────────────┘
```

Logical pixel sizes at 100% UI scale: title 44, options bar 48, document bar 40, status 28, toolbar width 52–56, page dock 140–180, inspector 260–300, icon 18–20, hit target 34–36 minimum. Use Qt logical pixels; support Windows DPI 100–200%. Splitters adjust both docks; collapse and restore without resetting canvas position. Persist geometry and dock visibility per user. At 1280×720 hide optional contextual items into overflow rather than overlap. At 1920×1080 a single canvas should receive at least 65% of workspace width by default, and >95% (excluding tool rail) in focus mode. Docks may be hidden independently. Full-screen is separate from focus mode.

### UI-01 · Toolbar and shortcuts

| Action ID | Icon concept | Tooltip (Vietnamese) | Default key |
|---|---|---|---|
| file.open | folder-open | Mở ảnh / thư mục | Ctrl+O |
| project.save | save | Lưu dự án | Ctrl+S |
| history.undo | undo | Hoàn tác | Ctrl+Z |
| history.redo | redo | Làm lại | Ctrl+Shift+Z |
| tool.select | pointer | Chọn vùng | V |
| tool.rectangle | dashed-square | Tạo vùng chữ nhật | M |
| tool.lasso | lasso | Tạo vùng tự do | L |
| tool.mask_brush | paintbrush | Tô thêm mask | B |
| tool.mask_eraser | eraser | Xóa khỏi mask (không xóa ảnh) | E |
| tool.pan | hand | Di chuyển canvas | H / giữ Space |
| tool.zoom | zoom-in | Phóng to / thu nhỏ | Z |
| view.mask | eye | Hiện / ẩn mask | K |
| view.raw | image | Xem ảnh RAW gốc | R |
| view.compare | columns | So sánh trước / sau | C |
| view.fit | maximize-horizontal | Vừa chiều rộng ảnh | 0 |
| view.zoom_in | plus | Phóng to | + |
| view.zoom_out | minus | Thu nhỏ | - |
| view.pages | panels | Ẩn / hiện danh sách trang | — |
| view.inspector | panel-right | Ẩn / hiện thuộc tính | — |
| view.focus | maximize | Chế độ tập trung | F |
| ai.detect | scan-text | Nhận diện chữ | D |
| ai.redraw_selection | wand-sparkles | Redraw vùng chọn | Ctrl+Enter |
| ai.queue | list-checks | Mở hàng đợi xử lý | — |
| file.export | download | Xuất PNG | Ctrl+E |
| region.add | plus | Thêm vùng mask | — |
| region.delete | trash | Xóa vùng mask | Delete (khi chọn vùng) |

Use QAction with stable action ID, centralized shortcuts, icon, tooltip, statusTip and enabled/checked rules. Tooltips include the shortcut when present, appear after approximately 400–600 ms, disappear on pointer exit, never cover hovered tool, and are accessible to keyboard and screen reader. Use focus indicators; keep Tab for keyboard traversal, never hijack OS shortcuts. Disable shortcuts while user types or edits numerical input. Space temporarily pans; key release restores previous tool even on focus loss. Disabled actions provide a short explanation in status bar/contextual hint. Use a single icon set (e.g. Lucide SVG under its license); no emoji icons. Do not mirror the primary Redraw action in several panels in production unless usability testing justifies it (prototype shows both for illustration).

### UI-02 · Context bar

Show only controls relevant to the active tool. Brush: size in RAW pixels, +/- adjustment, optional hardness. Eraser: mask size. Rectangle/lasso: add/subtract mode, optional edge expansion. Select: region count and active region. Pan/zoom: view controls, no meaningless brush options. Mask preview opacity is a visualization setting, not edit permission or output alpha. Advanced AI parameters are behind a collapsible inspector section; everyday users choose Auto / Fast Clean / Deep Redraw and do not need to configure steps or samplers.

### UI-03 · Canvas / image viewing

Use `QGraphicsView` + image/preview tile provider initially (alternative renderer requires ADR). Show long webtoon images in native aspect ratio. Fit width default; preserve zoom anchor at mouse position and map pointer coordinates to RAW pixel coordinates via inverse transform. Mouse wheel scrolls vertically, Ctrl+wheel zooms, Space+drag pans. Canvas never rescales the saved RAW or changes color profile. Show a translucent overlay only in the UI. Overlay may display candidate mask, approved mask and selected region outline independently. Tool operations edit mask only; the eraser never edits the source. Zoom/pan are view-only operations and must never dirty the project. Render thumbnail and viewport tiles from cached pyramids; do not run AI at screen refresh frequency.

Views: working result + mask, RAW only (read-only), before/after split with linked zoom/scroll, optional blink/slider later. Selection stays associated with RAW coordinates, not rendered preview dimensions. User can see pixel diff at 100% zoom. Avoid side-by-side mode when too narrow; offer toggle view. Imported portrait/landscape images must remain correctly proportioned; handle EXIF explicitly and record any normalization. File bar always reports true decoded working dimensions (not preview size). 

### UI-04 · Page dock

Virtualized thumbnail list in natural filename order; one row per page, icon + text accessible state: pending, mask ready, running, review, approved, failed, exported. Display filename and counts, not giant cards. Support multi-select, next/previous, jump to page, filter unfinished/needs review, resize/collapse. Changing pages preserves per-page masks, results, undo history policy and view state. Unsaved edits must not silently disappear. Context menu: open original read-only, re-detect, queue page, reveal output, retry failed. Never delete source files from the editor.

### UI-05 · Inspector

Sections can collapse: active tool/region, redraw model preset, regions list, RAW LOCK, current jobs. Region list contains type (speech/SFX/unknown), selected state, processing state, model and review flag, optional uncertainty. Clicking region scrolls canvas to its bounds. Region context menu: rename, edit mask, change engine, retry, inspect candidate. Region candidate gallery (P1) supports 2–4 alternatives, RAW context and selection. Manual quality review is optional and is never implied merely by exporting. RAW LOCK is always enabled for supported clean/redraw export; show test status as not checked / pass / fail, never claim pixel verification before checking. Hide developer settings behind advanced controls; display GPU capability and backend errors with actionable plain Vietnamese.

### UI-06 · Job queue and export

Queue opens as dock or bottom drawer only when needed. Per job: page, region, model, current stage, elapsed duration, state, cancel/retry. Progress must be based on real backend events or indeterminate; never use fabricated percentages. Allow editing unaffected pages while worker runs. If mask revision changes during job, mark resulting candidate stale; do not silently apply it. Export dialog: folder, filename scheme, PNG default, selected/all technically valid pages, overwrite disabled by default, per-page validation summary. Export rejects invalid RAW LOCK results with precise reason and directs user to affected region. Toast for non-blocking success/info; persistent inline errors for failed tasks; confirmation for destructive project operations, never confirmation on routine mask strokes.

## 3. Theme tokens and typography

| Token | Default |
|---|---|
| background.canvas | #17181B |
| background.chrome | #222327 |
| background.elevated | #292B30 |
| border | #34363B |
| text.primary | #E6E7E9 |
| text.secondary | #A7A9B1 |
| accent.active | #A3C879 |
| accent.mask | #FF7184 (45% display opacity by default) |
| warning | #D8B481 |
| error | #F08B93 |
| spacing | 4, 8, 12, 16 logical px |
| corner radius | 4–6 logical px |

Segoe UI by default on Windows, 12–13 px body, 12 px dock headings, 11–12 px metadata, 13–14 px key controls. Optional Nunito only after Vietnamese glyph and small-text readability tests, not required dependency. Keep numeric dimensions and progress tabular where possible. Icons use currentColor and do not inherit mask opacity. Verify contrast WCAG 2.1 AA where practical (4.5:1 normal text, 3:1 icon/interactive boundary). Avoid animations other than brief subtle tooltip/focus transition; never animate AI progress artificially.

## 4. Architecture and implementation contract

Suggested modules (adapt to existing repository; do not restructure working backend just for UI):

```text
core/ui/
  main_window.py          # QMainWindow, layout, actions/docks
  actions.py              # stable action IDs, shortcuts, enabled state
  theme.py                # tokens, QSS, SVG icon provider
  canvas/                 # viewport transforms, tile cache, mask overlay, tools
  docks/                  # pages, inspector, queue
  dialogs/                # import, export, settings, errors
  viewmodels/             # project, page, region, job state
  resources/icons/        # licensed SVG assets
```

UI -> application service -> domain/backend, never call model inference from widget slots. Use Qt signals/slots or queued event bridge; all widget updates on main thread. Keep GPU work in the existing worker/service; use one inference queue by default on 16 GB VRAM. Large decode, thumbnail generation and export must not block UI. No dependency on browser or cloud service; HTML is visual reference only, not required runtime. Interfaces below describe intent, not mandate method names if PRD already specifies contracts:

- `ProjectViewModel`: active page, page selection, revision, dirty flag, page list, view preferences.
- `CanvasViewState`: zoom, origin, view mode, tool, overlay visibility/opacity. This state is separate from domain image pixels.
- `RegionViewModel`: stable ID, RAW-space bounds, mask revision, engine preset, candidate IDs, review state.
- `JobViewModel`: stable job ID, page/region IDs, mask revision, stage, real progress or null, cancellation status, error.
- `ActionRegistry`: stable ID → command, enabled state, checked state, accessible text, shortcut.
- Mask edits use command pattern/undo stack. Undo should restore exact mask state (including erase and region operations); original asset is immutable. Cache is bounded and invalidated by page/revision. Model availability comes from backend capability discovery; do not hardcode list assumptions into widgets.

## 5. Priorities and acceptance tests

| ID | Priority | Given / When / Then |
|---|---|---|
| UI-T01 | P0 | Hover or keyboard-focus each enabled icon: tooltip identifies action and shortcut; accessible name exists; active tool visibly marked. |
| UI-T02 | P0 | At 1280×720, 1920×1080, Windows 100/125/150/200% scaling: no overlapping or clipped essential controls; overflow and collapsible docks work. |
| UI-T03 | P0 | Load RAW 1440×6151 and landscape fixture: canvas/thumbnail preserve aspect; file bar reports true W×H; exported size is unchanged. |
| UI-T04 | P0 | Paint/erase/undo/redo at multiple zoom and pan positions: masks match RAW pixel coordinates exactly; original untouched; overlay toggles never change mask data. |
| UI-T05 | P0 | Switch pages with edits, then return: mask and result retained; no accidental data loss. |
| UI-T06 | P0 | Run AI mock job and actual job separately: GUI remains responsive, states update by real events, cancel/retry works, error displayed; stale result not auto-applied. |
| UI-T07 | P0 | Compare RAW and candidate: linked zoom/scroll, RAW read-only, mask hidden in RAW mode; selecting/scrolling does not alter output. |
| UI-T08 | P0 | Collapse both docks via F: canvas expands; restore returns previous workspace. Space pan and tool keys work; typing and Tab traversal unaffected. |
| UI-T09 | P0 | Export current valid region/page without a manual quality approval: original checksum unchanged; PNG dimensions and all pixels outside approved final mask match source decoded working pixels exactly. Deliberate failure blocks export and explains why. |
| UI-T10 | P0 | Start offline with missing backend/model: editor opens; unavailable actions explained; no fake success or network requirement for editing. |
| UI-T11 | P1 | 100-page project: thumbnail virtualization and bounded cache; queue does not freeze UI; actual performance captured on target hardware. |
| UI-T12 | P1 | Restore layout after restart; candidate gallery; export selected/all technically valid pages, clear partial/failure summary. |

Performance targets are proposed, not measured: tool selection/hover response perceptually immediate; pan/zoom target >=30 fps on visible cached tiles; main thread no prolonged blocking during jobs. Capture profiling on RTX 4060 Ti 16GB + 64 GB RAM; document exact fixtures, hardware, versions, observations. Never report a mock/UI test as actual AI quality or GPU performance.

## 6. Agent handoff rules

1. Read PRD and AGENTS.md first; treat this specification as subordinate where they conflict. Log and resolve contradictions instead of silently rewriting requirements.
2. First inspect existing code and tests, then build shared actions, theme and shell, followed by canvas+mask, page dock, inspector/queue and integration. Use isolated branches; coordinate shared action/state contracts before parallel work.
3. Do not change RAW invariants or mock progress to finish a UI task. A temporary mock worker is allowed only in clearly labeled test/dev mode.
4. Keep all UI text in a central Vietnamese localization resource where practical. Preserve stable action IDs. Add new model adapters via backend registry; never hardcode AI model implementations into toolbar widgets.
5. Submit screenshots at 1280×720 and 1920×1080, test evidence for relevant UI-T IDs, exact commands and failures, and an updated changelog/status. Real GPU tests are required before claiming full integration.
6. Future additions (translation/typesetting, PSD layers, plugins, model marketplace) belong in independent optional docks/services; do not add icons permanently until feature is approved and implemented.

## 7. Prototype limitations / decisions to validate

The supplied HTML is a standalone demonstration with synthetic comic art, sample page/region names and a simulated result. It illustrates button hover, tool selection, mask scribbles, zoom, pan, compare toggle and panel visibility. It is not the PySide6 application; no actual text detection, AI, project persistence, pixel validation or PNG export. Imported images are preview-only; the simplified sample canvas uses illustrative proportions and coordinates rather than a real 1440×6151 RAW. It is not evidence of image quality, UI performance or production correctness. The proposed graphite/green theme, dock widths, default shortcuts and which actions stay visible are design decisions for review and can change without changing PRD processing requirements.
