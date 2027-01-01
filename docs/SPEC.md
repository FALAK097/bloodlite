# Bloodlite · SQLite viewer for the browser

**Product and engineering specification · Revision 1.0 · 29 December 2026**  
**Status** Proposed implementation contract. Bloodlite is a working name. Timings and limits below are release targets, not measured results.

> Open a SQLite snapshot, find the record you need, follow a relationship and leave without handing your database to anyone.

The first release does one job. A developer can inspect a local SQLite file without an account, an installation, a backend or changes to the original file. Cloudflare serves the static application. All database processing happens on the user's device.

> **Implementation amendments (January 2027 shipped build).** This revision 1.0 remains the original product/security contract; the following deliberate amendments supersede it where noted:
> - **Theme and logo:** dark theme uses `#191919` main / `#202020` sidebar; optional light theme uses `#FFFFFF` main / `#FBFAF8` sidebar with `#2C2C2B` default text and no grey shades. The original Bloodlite stacked-pages mark is recolored red; Blood-lang.org is style inspiration only. A Privacy header control is no longer shown; guarantees are documented in README, SECURITY and ARCHITECTURE.
> - **Local persistence (supersedes SEC-02 #3):** `localStorage` stores the theme preference (`bloodlite.theme`) and workspace state (`bloodlite.workspace`); IndexedDB `bloodlite-local/kv/snapshot` stores the current database snapshot locally for restore on refresh. Nothing is uploaded (`connect-src 'none'`); Close database clears workspace and snapshot, keeping only the theme preference.
> - **Limits and demo:** snapshot limit is 100 MiB with a 384 MiB WASM memory ceiling (initial 128 MiB standard/32 MiB constrained draft); bundled demo includes Bookshop plus a 1,000,000-row `records` table; 100-row explicit pages remain with an 8-page LRU result cache.
> - **UI:** Hugeicons local sprite/inline symbols, wide command palette, custom dropdowns/checkboxes, full-page Schema map/Other objects/Database info/Search all/Compare snapshot, collapsible sidebar, session database switcher, SQL editor gutter/brackets/indent, selected-row exports and exact row count are shipped. The app remains read-only; no editing/writes are implemented.

**Reading guide** · [Release scope](#scope) · [Experience](#experience) · [Visual system](#design) · [Browser architecture](#architecture) · [Security](#security) · [Performance](#performance) · [Cloudflare](#deployment) · [Acceptance tests](#tests) · [Build order](#delivery) · [References](#references)

<a id="scope"></a>

## 1. Product decisions

| Decision | Required behavior |
| --- | --- |
| Audience | Developers inspecting an app snapshot, debugging a record or checking the result of a migration. |
| First success | Open the app, choose a file and see useful data without a setup screen. A bundled sample makes this possible without a personal file. |
| Product boundary | One read-only database per browser tab. Browse, query, search, inspect, copy and export. No writes, accounts, remote URLs, sync, collaboration, spreadsheet import or dashboard builder. |
| Technology | First-party UI behavior, state, query policy, data processing and database engine in Blood. Compile to WebAssembly. Use Blood Web and local CSS. Audit the browser adapters before release. |
| Hosting | Static Cloudflare Pages project on a dedicated origin. No runtime server, Pages Functions, Cloudflare Worker, D1, KV, R2, API, authentication or analytics. A browser Web Worker runs locally. |
| Data lifetime | Memory for the current session. No retained file handles, databases, SQL history, filenames or preferences across reloads. A deliberate copy or download creates a user-controlled copy. |
| Distribution | Open-source repository. Proposed MIT license for original code, with dependency notices, build instructions, sample generator, benchmarks and a security reporting policy. |

**How to use this spec.** IDs beginning with UX, DB, SEC, PERF and OPS are requirements. Tests in section 8 are release gates. Deliver a vertical slice before expanding scope. If a required capability is absent, document it and keep that feature disabled. A reduced preview must be labeled as such. Do not mark v1 complete until all gates pass.

### 1.1 The interaction worth demonstrating

Open the bundled **Bookshop** database. Choose **orders** and apply the numeric filter **id equals 1042**. Select its customer ID. The inspector reveals the customer without losing the filtered order list. Press Escape to return to the exact original cell. Switch to SQL, run a read-only join and download those results. Disconnect the network before opening the sample and repeat the entire flow.

This is the design benchmark. The user should never have to remember an ID, rebuild a filter or wonder which data they exported.

<a id="experience"></a>

## 2. Screens, behavior and copy

### UX-01 · Start and open

Use one static URL, `/`. Keep the tab title **Bloodlite · SQLite viewer** throughout. The first screen is the tool. Skip marketing sections, signup prompts, onboarding tours and a fake recent-files list.

- A 48 px header has an original small stacked-page mark and the wordmark at left. Theme, keyboard help and **Privacy** sit at right. These open local controls.
- Center a 480 px wide opening area slightly above the vertical midpoint. Use a 24 px title **Open a SQLite database**, one quiet line **Your file stays on this device.** and one filled **Open database** button. A secondary text button reads **Try sample database**. Show **or drop a .db, .sqlite or .sqlite3 file** on pointer devices.
- During startup render the static shell immediately. Keep file actions disabled until the engine and local resources are ready. If delayed beyond 300 ms, show **Starting the local viewer…**. Provide **Retry loading app** before accepting any file if loading fails.
- A file drag highlights the entire window with a thin accent outline and a lightly tinted surface. Reject folders, URLs, pasted HTML and multiple files. Prevent browser navigation on drop. File extensions are hints. Validate bytes independently.
- A selected file passes the checks in DB-01. On success open the first ordinary user table in deterministic name order, or the first supported view if no table exists. For an empty database show **No tables or views in this database** and **Open another file**. Never execute arbitrary saved SQL on open.
- **Privacy** opens a compact sheet with the exact copy in SEC-01 and a **Close database** action whenever a file is open. Bundle all help text locally.

### UX-02 · Workspace layout

Design at 1440 × 900 first. At this size the sidebar occupies 232 px and the inspector, when open, occupies 344 px. Give the remaining width to the data. One continuous workspace, flat surfaces and shared dividers.

| Region | Contents | Behavior |
| --- | --- | --- |
| App bar, 44 px | Mark, file menu with truncated basename, **Read-only** label, command button, appearance, help | File menu contains Open another, Database info and Close. Use the filename only in the workspace. Never put it in a URL, document title or browser notification. |
| Explorer, 232 px | Search objects, Tables, Views, Indexes, Triggers | Resizable from 192–320 px. Show object counts, never expensive row counts on startup. Hide internal objects by default. |
| Main navigation, 40 px | **Data**, **Structure**, **SQL** | Text tabs with a thin active underline. Remember each tab's position while the file stays open. |
| Context toolbar, 40 px | Object name, search in table, Filter, Sort, Columns, Export | Keep uncommon commands in one overflow menu. Show active filters as removable chips only when applied. |
| Main content | Virtualized data grid, structure view or query editor and results | Preserve horizontal space. Each scrollable region owns its own scrollbar. |
| Inspector, 344 px | Record fields, value view or referenced record | Resizable from 300–480 px. Opening it must keep the active cell in view. |
| Status bar, 26 px | Visible range, selection summary, elapsed time and activity | Example **Rows 201–250 · 2 filters · 18 ms**. Show an exact total only when known. |

Dragging a splitter previews the new width without rerunning SQL. Double-click resets it. Keyboard users can focus a separator and adjust in 8 px steps. Collapsing a panel returns focus to its toggle.

### UX-03 · Explorer and table navigation

- Object search matches names and column names. Matching a column reveals its parent and the matched field. Use a local metadata index. Show matches as indexing progresses.
- Only the selected group and selected object need persistent emphasis. A hover reveals a small actions menu with **Copy name**, **Copy CREATE statement** when available, and **View structure**. Keep these actions reachable by keyboard.
- Opening an index or trigger shows its definition as inert text and a link to its owning table. No execution or editing. Selecting a table from SQL changes the active object without replacing the SQL draft.
- Save scroll position, sort, filters, visible columns and focused cell per object for this session. Restore by stable key where available. Clear on file close.

### UX-04 · Data grid

The data itself is the primary visual feature. Use a sticky header, a compact row-number gutter and a thin separator between rows. Row numbers describe the current result order, never database identity.

1. Load the first window. Scroll in both directions. Resize columns, pin one data column, hide or reveal columns, and reset the layout. Double-clicking a divider fits the loaded sample only. Never measure the entire table.
2. Click a header to cycle ascending, descending and unsorted. Shift-click adds a sort key, up to three. Show precedence visually and in accessible labels. Apply sorting and filtering to the complete relation before pagination.
3. A filter popover presents field, type-valid operator and value. Support equality, inequality, ranges, literal contains, starts with, IS NULL and IS NOT NULL. Combine clauses with AND. Escape dismisses the draft. Enter applies. **Clear all** removes active filters without losing column choices.
4. Differentiate SQL NULL, an empty string, whitespace, numeric zero, text "0" and an empty BLOB. Render NULL as a muted italic token, empty text as two quotes, binary as **BLOB · 12 KiB** and numbers right aligned. Show a type label in the inspector.
5. Single click focuses, Shift-click extends a rectangular selection within the current window, double-click or Enter inspects. Keep the focused cell visible when scrolling or resizing. No fake editable cursor or writable cells.
6. Copy one cell as its displayed scalar or copy a small range as spreadsheet-safe TSV. Provide an explicit **Copy exact value** in the inspector for full text, with a warning for formula-like text. Never copy an ellipsis as if it were the full field. See SEC-05.
7. For no matches, keep headers and criteria visible and show **No matching rows** with **Clear filters**. For an empty table, show **This table has no rows** with **View structure**.

### UX-05 · Inspector and relationships

The inspector header names the table and key, followed by Previous, Next and Close. List fields in schema order with persistent labels, declared and actual types, and selectable values. Show formatted JSON only after bounded parsing, alongside a **Raw** tab. Preserve exact integer tokens. BLOBs receive a size and bounded hexadecimal preview. Do not render HTML, images or documents from database bytes.

For a declared foreign key, offer **View related record**. Resolve composite keys together with bound values. Null keys have no link. Missing targets show **Referenced record unavailable**. For the sample, `orders.customer_id = 17` opens `customers.id = 17` inside the inspector. Add a back action and a short breadcrumb. At most eight nested records. A cycle returns to the matching breadcrumb. Escape pops one level before closing the inspector.

### UX-06 · Structure and database info

**Structure** shows columns in ordinal order with declared type, nullability, default, primary-key position and foreign-key target. Below, show indexes including uniqueness, inbound and outbound relationships, triggers and copyable, syntax-highlighted original DDL. Mark unavailable metadata **Unknown**. Do not infer relationships from column names. An object without stored DDL still has a meaningful metadata view.

**Database info** shows file size, reported page size, encoding, table/view counts, engine and build versions, tested limits and read-only status. No absolute paths. No automatic full scans.

### UX-07 · SQL workspace

- Use a monospaced editor above a results grid with a draggable horizontal divider. Default editor height is 32% of available space. Include line numbers, Blood-based token highlighting, bracket matching, local schema completion, **Run**, **Cancel**, **History** and **Export result**. No external code editor or language server.
- Run the selection, otherwise the whole document. Exactly one permitted statement per run. Never auto-run text on paste, history navigation or file open. If no SQL is present, offer **Insert sample SELECT** for the current table using a correctly quoted identifier.
- The results toolbar labels the last successful query, returned rows, elapsed time, and any cap. If text changes, mark the existing result **Previous result**. On error keep the draft and show a safe, local message with line and column when known. Do not mistake an old result for the failed query.
- History stores the last 20 successful statements in memory. Selecting one inserts its text without running it. Provide **Clear history**. Discard on close. No local storage, spellcheck, browser autocomplete or autocorrect for sensitive inputs.
- User SQL must pass SEC-03. If enforcement is unavailable, show **SQL is unavailable in this build** with an explanation. This blocks a full v1 release.

### UX-08 · Search, commands and export

**Find in table** searches eligible text columns in the active table with literal matches. Identify the scope. Use a 200 ms debounce on small tables, cancel superseded work and require Enter for unindexed scans on large or unknown-size tables. Explain case rules. No unannounced normalization.

**Search database** is an explicit command. Ask for a term and scope first. Search ordinary eligible tables sequentially, show progress by table, and group matches by table and column. Cap at 100 matches overall, 10 per table. Label skipped, timed-out and partially searched tables. Stop on demand. Never report zero matches for an incomplete scan.

**Command menu** opens a centered, keyboard-driven panel up to 560 px wide. Group actions, tables and views. Show shortcuts and search local metadata. No network search, content suggestions or telemetry.

**Export** always labels the source. Offer **Filtered table**, **Selected rows** or **Last query result** only when applicable. Show columns, order, format, limit and whether the result is partial before download. Use generic filenames. CSV and JSON are output formats only. Export never changes the source file.

### UX-09 · Keyboard, responsive behavior and focus

| Input | Expected behavior |
| --- | --- |
| Ctrl/⌘ K | Command menu. Provide a visible button if the browser reserves the shortcut. |
| Ctrl/⌘ O | File picker from a direct user gesture, with replacement confirmation for an active session. |
| / | Focus table search while the grid is active. Never intercept typing inside an input. |
| Arrows, Home, End, Page Up/Down | Move between grid cells, row boundaries and visible windows. Move the data and focus together. |
| Enter, Escape | Inspect a record or confirm the focused action. Escape dismisses the top layer, then restores prior focus. |
| Ctrl/⌘ Enter | Run selected SQL or current draft in the SQL workspace. |
| Ctrl/⌘ C | Respect native text selection first. Otherwise copy the focused grid selection. |
| ? | Open shortcut help outside text inputs. Single-key shortcuts are scoped and can be disabled for the session. |

- **≥1200 px** — dock the explorer. Dock the inspector if at least 600 px remains for data, otherwise overlay it.
- **768–1199 px** — collapsible explorer with a narrow toggle. Inspector overlays the right edge. Keep Data, Structure and SQL reachable in one tap.
- **<768 px** — open the explorer from the header as a sheet. Use a full-height inspector with a back button. Keep horizontal overflow inside the grid. Stack SQL and results with a visible switch. Place secondary commands under More. Drag and drop always has a file-picker equivalent.
- **Accessibility** — target WCAG 2.2 AA. Tab enters the grid once. Use a roving tab stop, semantic grid headers, logical row/column indices, `aria-rowcount="-1"` when unknown, and an accessible sort summary. Provide a paged native table mode for screen readers. Announce completed operations, never each recycled row. Focus remains visible through virtualization. Restore focus after dialogs. Offer button alternatives to dragging. Support 200% zoom, forced colors, reduced motion and touch targets of at least 44 px on coarse pointers.

### UX-10 · Closing, replacing and recovery

**Close database** ends the session and returns to the opener. If a query draft, running job or pending export exists, show **Close database and discard this session?** with **Keep open** as default. Never imply unsaved changes to the source. Choosing another file while one is open requires confirmation before destroying session state. Cancelling the picker retains the existing view. On a confirmed replacement, close the old session before fully ingesting the new file.

| Condition | Inline message | Recovery |
| --- | --- | --- |
| Invalid, truncated or encrypted header | This file is not a readable SQLite 3 snapshot. | Explain encrypted formats are unsupported. Choose another file. |
| WAL mode or journal sidecar | Open a standalone database backup. | Explain recent changes can live outside the main file. Never suggest deleting sidecars. |
| File exceeds tested cap | This file exceeds the local limit for this device. | Show actual size and limit before allocating memory. Open a smaller snapshot. |
| Unsupported object or extension | This object needs a feature unavailable here. | Keep safe metadata visible. Offer a different object. |
| Query denied | Only one read-only query can run here. | Preserve the draft, identify the blocked operation when safe. |
| Query stopped or timed out | Query stopped. Your file is unchanged. | Clear partial results or label them incomplete. Offer a narrower query. |
| Engine crash or memory failure | The local viewer stopped. | Release the worker, clear stale data, offer Reopen or Choose another file. Never auto-retry. |
| Download or clipboard permission denied | Your browser blocked this action. | Offer manual text selection or a new explicit download. |
| App cannot initialize | This browser could not start the local engine. | Explain the missing capability. Do not accept a file or route to a server. |

<a id="design"></a>

## 3. Visual design contract

Aim for Linear's level of typographic care, density and keyboard fluency. Use an original mark and layout. A developer should be able to stare at 30 rows for an hour without fighting the chrome. At rest the strongest elements are the selected object, focused cell and the data.

### 3.1 Color tokens

| Semantic token | Dark | Light | Use |
| --- | --- | --- | --- |
| Canvas | `#101113` | `#FFFFFF` | Grid and editor |
| Sidebar | `#151619` | `#F7F8FA` | Navigation and header |
| Raised | `#202226` | `#FFFFFF` | Menus and inspector |
| Hover | `#24272C` | `#EEF1F4` | Transient row feedback |
| Divider | `#2B2E34` | `#E2E5EA` | Decorative separators only |
| Primary text | `#F1F2F4` | `#181B20` | Data, labels and titles |
| Secondary text | `#A8AFBB` | `#535D6C` | Metadata, shortcuts and NULL |
| Accent / focus | `#74D9C3` | `#006C59` | Active state and visible focus |
| Selected surface | `#173731` | `#DAF5ED` | Selection fill, paired with a solid edge |
| Danger text | `#FFA5A5` | `#AD2236` | Errors and blocked operations |

Default to the system theme. Use dark ink on dark-theme mint buttons and white on light-theme green buttons. Verify real rendered states at 4.5:1 for normal text and 3:1 for essential graphical boundaries and focus indicators. Never use a faint decorative divider as the sole control outline.

### 3.2 Typography and rhythm

- Local system sans stack for chrome. Local system monospace for SQL, identifiers and values that benefit from exact alignment. Use tabular digits. Never fetch fonts. No remote icon library.
- Sizes and line heights in CSS pixels. Opening title 24/30 at 600, workspace title 14/20 at 600, controls and grid 13/20 at 400–500, secondary text 12/16, SQL 13/21. No uppercase paragraphs. Use 16 px inputs where smaller text causes mobile zoom.
- Spacing scale 4, 8, 12, 16, 24, 32. Grid rows 32 px standard or 26 px compact. Header cells 34 px. Content inset 12 px. Controls 30–32 px high on desktop. Use a single 16 px outline icon family, 1.5 px stroke. Icon-only buttons need names and tooltips.
- Corner radii 5 px for controls, 8 px for menus, 12 px for dialogs. Shadows only on floating layers. No gradients, glow, ornamental charts, oversized dashboard cards, unnecessary pills or decorative animation.
- Selection changes are immediate. Hover transitions 80 ms, menus 110 ms, inspector 150 ms maximum. Animate opacity and small transforms only. Reduced motion removes movement. Delay progress indicators by 150 ms except the startup threshold in UX-01. Reserve final dimensions while loading.
- Verification screenshots must include both themes at 1440 × 900, 1024 × 768 and 390 × 844. Review opening, dense table, nested inspector, query error and export. Check a 320 px viewport and 200% zoom manually. No clipped controls, double vertical page scrollbars, layout jumps or lost focus.

<a id="architecture"></a>

## 4. Blood and browser architecture

### DB-01 · Validate feasibility before building the full UI

Blood is pre-alpha. The [Blood package index](https://github.com/anomalyco/blood/blob/dev/pkg/README.md) lists SQLite 3 file access and a WebAssembly interface for `bsqlite` and `bsqlite.cabi`. [Blood Web](https://github.com/anomalyco/blood-web) provides browser rendering and JavaScript host support. Neither fact proves the specific read-only, resource-control or compatibility guarantees required here.

The first working slice must open a real SQLite file generated outside Blood, read its schema, return a bound query, display exact signed 64-bit integers and cancel a long operation in the browser. Test the production CSP at this stage.

| Check | Pass criterion | If unavailable |
| --- | --- | --- |
| Existing-file input | Read a local snapshot through a memory-backed or read-only file interface, with no filesystem writes or network calls. | Implement and review the missing Blood adapter. Block the viewer until proven. |
| SQL policy | A full parser or engine authorization mechanism distinguishes statements and effects, including nested constructs. | Ship only a clearly marked browse preview using safe object reads if independently proven. Block free-form SQL. |
| Resource control | Bound memory and execution, interrupt or replace a stuck worker, and reject malformed input safely. | Lower limits or stop the release. |
| Browser bridge | Local file selection, binary transfer, worker recovery and download work under restrictive headers. | Extend the narrow Blood Web host adapter, document each capability and review the change. |
| Correctness | Compare supported queries, metadata, values and ordering against upstream SQLite on the same fixtures. | Document unsupported features. No silent partial or fabricated rows. |

Do not assume a SQLite C API is present in bsqlite. Record exact versions, evidence and gaps in the repository. No silent engine swap, bundled SQLite C fallback, React rewrite or server workaround. If the Blood implementation cannot meet the contract, document the blocker before changing the design.

**Input policy.** Read file size and the first 100 bytes first. Require a valid SQLite format 3 header, plausible page size including SQLite's encoding for 65536, compatible read/write versions and complete pages. Reject zero-byte files with a clear message. Require a stable standalone snapshot. Reject recognized WAL headers, separate journal files and multi-file selections in v1. A main file alone cannot prove the absence of an external journal. Explain this in help and ask for a consistent export from the originating app. Never rewrite the header. Verify deeper structures through the bounded engine.

### DB-02 · Components and ownership

| Proposed module | Responsibility |
| --- | --- |
| `app/shell` | Blood Web entry, accessible DOM, workspace transitions and keyboard routing |
| `app/grid` | Viewport math, cell selection, pinned headers, focus restoration and row recycling |
| `app/inspector` | Typed previews, bounded drill-down and return stack |
| `app/query` | SQL editor, commands, filters, history and result state |
| `engine/session` | One dedicated browser worker per open file, snapshot access and cleanup |
| `engine/policy` | Deny-by-default operation policy, allowed features and hard limits |
| `engine/catalog` | Schema, relationships, type metadata and identifier validation |
| `engine/read` | bsqlite integration, parameter binding, pagination, typed batches and search |
| `engine/export` | Bounded, escaped CSV, TSV and JSON serialization |
| `host` | Blood Web adapters for browser capabilities, generated packaging and asset checks |
| `tests` | Fixtures, differential tests, UI flows, privacy checks, visual baselines and benchmarks |

Use Blood for all application decisions. The browser adapter only transports bytes and events, applies DOM changes and handles explicit browser APIs. Keep a manifest of any host JavaScript and its purpose. Do not move parsing, SQL generation, filtering or policy into JavaScript. Do not market the build as JavaScript-free.

### DB-03 · Session and messages

States proceed from boot to ready, validating, opening and active. Active permits one expensive job at a time. Cancellation returns to active or recovery. Closing invalidates the session before cleanup. A fatal error transitions to recovery with the file released.

- UI-to-worker messages carry a protocol version, opaque session ID, monotonically increasing request ID, operation and bounded payload. Supported operations include open, catalog, page, inspect, related, query, search, export, cancel and close.
- Responses use the same IDs with a typed payload, progress, completion or a stable error code. Reject unexpected message types, stale sessions, superseded requests and impossible lengths on both sides. Use transferables for large binary batches. Never serialize an entire database as JSON.
- Keep file access and engine memory in the worker. Prefer range reads if the pinned engine permits them. If a full copy is unavoidable, measure all simultaneous copies and lower the file cap accordingly. Do not call a full-copy implementation zero-copy.
- Keep interactive UI and cancellation independent of worker execution. A tight WASM loop may prevent a worker from receiving cancel. Maintain a main-thread watchdog that terminates the worker after a short grace period. Reopen only on explicit action from the current session's in-memory source or file picker. Do not retain a recovery handle after Close.
- Use typed cells for NULL, signed 64-bit integers, floating values, text and binary. Pass integers as lossless decimal strings or a proven binary representation. Never route them through a JavaScript Number. Display duplicate query column names by ordinal without losing either value.

### DB-04 · Reading and pagination

Use a bounded virtual viewport over pages. Start at 200 rows per batch, shrink for wide results, maximum 1 MiB per transferred page. Prefetch one adjacent page in the direction of scrolling. Cache at most eight pages and 16 MiB of result data per session, whichever comes first. Evict by least recent use. Invalidate affected results when object, sort or filter changes.

Choose stable ordering using a verified unique non-null key, composite key or accessible rowid when valid. Resolve shadowed rowid names. Handle WITHOUT ROWID tables. Include deterministic tie-breakers in generated sorts and match SQLite null and collation behavior. Use keyset pagination where supported, otherwise maintain a bounded forward cursor or explicit page navigation. For arbitrary query results, preserve user ordering and never splice pagination clauses into untrusted SQL.

Show a range and **More available** when the total is unknown. Counting is an explicit cancellable action. Avoid a full COUNT, deep OFFSET scan or whole-table sort on first paint. Keep search results separate from grid state. Expose no binary content until explicitly inspected.

<a id="security"></a>

## 5. Security and privacy requirements

### SEC-01 · User-facing promise and limits

Use this in the privacy sheet.

> Cloudflare delivers the app and receives normal web request details such as your IP address. Bloodlite opens your database in this browser. It does not upload your file, file name, searches, queries or results. There is no account or saved database history. Closing the database clears the app's session. Anything you choose to copy or download is handled by your device.

Only ship this wording after the network and storage tests pass. The app must work in a loaded tab after the network is disconnected. A fresh visit normally needs the network. No installed offline cache or service worker in v1.

The trust boundary includes the delivered build, Cloudflare hosting, the user's browser and device. A compromised deployment, malicious extension, clipboard sync, external backup, browser crash dump or compromised OS can defeat local confidentiality. Do not claim air-gapped operation, secure RAM erasure or zero hosting metadata. Provide a reproducible static build and local HTTP serving instructions for users who need to inspect and run a pinned release independently.

### SEC-02 · No data egress or hidden persistence

1. Serve all code, styles, icons, help and sample data from the app origin at boot. No remote fonts, analytics, hosted editor, crash reporting, pixels, ads, session replay, AI API, update checks, social widgets, previews or external resource hints. Disable Cloudflare script injection and beacon features.
2. Once Ready, require **zero app-initiated network requests** during open, use, errors, cancellation, replacement, download and close. Do not put private values in paths, query strings, fragments, titles, browser history, navigation targets, CSS, telemetry, error reports or console logs. Disable automatic link detection. Do not turn cell values into clickable URLs.
3. No app cookies, IndexedDB, localStorage, sessionStorage, Cache API, OPFS, saved handles or service worker. Ordinary browser HTTP caching of static app assets is allowed. Never put user bytes in those assets. Never send data to another tab, parent frame, opener, broadcast channel or shared worker.
4. No sensitive drafts in form submission or browser restoration. On close or pagehide, invalidate outstanding work, terminate workers, release byte and File references, revoke download URLs, clear results, undo buffers, editor, search, filters, selection and DOM content. Restore from browser back-forward cache into an empty opener. A hidden tab alone does not discard work.
5. Treat all exception details from the engine as sensitive. Map failures to curated local codes. Diagnostics may show only app and engine version, capability flags and generic error codes. Debug fixtures must be synthetic.

### SEC-03 · Read-only enforcement

Protect the original file and restrict what the engine can execute. A read-only label or checking for the first word SELECT is insufficient.

- Never request write permissions. Use a read-only source and immutable snapshot semantics with no writable filesystem, network, extension loader, shell or dynamic linking capability. Any scratch memory is bounded and discarded. Deny file attachment and alternative database paths.
- Validate SQL with the engine's parser and authorization controls where verified, or a reviewed full parse-tree allowlist in Blood that compiles only explicitly supported operations. Deny unknown syntax and capabilities. Ensure the executed statement is exactly the authorized one. Reject unparsed trailing content. Never use regexes, comment stripping or semicolon splitting as the security boundary.
- Permit a single SELECT, including verified read-only CTEs, joins and approved built-in functions. A trailing SQL delimiter and comments may be accepted by the parser. Deny mutation, schema changes, transactions, attachment, user PRAGMAs, VACUUM, extension loading, virtual modules, file helpers and unapproved functions at any depth. No arbitrary user-defined functions. Keep trusted catalog reads narrowly scoped and isolated from editor input.
- Apply equivalent controls to views, expressions, generated columns, schema functions and implicit execution. Treat schema objects as untrusted. If safety cannot be demonstrated for an object, show inert metadata only. Disable automatic execution of unsupported views.
- Derive generated identifiers solely from the validated catalog and quote them with correct SQLite identifier escaping. Bind all values. Validate sort directions and operators against closed enums. Escape literal wildcard characters for contains filters. Never concatenate user-entered values into generated queries.
- Test that refusals have no side effects, including temporary state. A query may be read-only and still consume excessive resources. Enforce SEC-04 independently.

### SEC-04 · Resource budgets and unsafe content

Initial conservative policy for the compatibility build. Limits can be lowered based on testing. Increasing them requires recorded memory and latency measurements on supported browsers.

| Resource | Initial limit and handling |
| --- | --- |
| Snapshot | 128 MiB standard profile, 32 MiB constrained profile. Use the lower profile until the larger one is verified on that platform. Reject before full read. |
| Engine | Enforce a maximum WebAssembly memory of 384 MiB standard or 128 MiB constrained, including input buffers. Track JS, browser and rendering memory separately. Fail safely when allocation fails. |
| SQL | 64 KiB text, one statement, bounded expression depth, result width, joins and recursion. Establish enforced engine limits in the feasibility report. Reject unsupported constructs before running. |
| Time | 5 seconds per interactive job. Explicit extended run up to 30 seconds. Search and export have 30 seconds total. Show partial state on interrupted search. No automatic retries. |
| User query result | Stop at 10,000 rows or 16 MiB of encoded results. Fetch incrementally. Mark incomplete data. No automatic export of truncated results. |
| Values | Grid preview 256 characters, inspector text chunks 64 KiB, BLOB preview 256 bytes, formatted JSON up to 256 KiB and depth 32. Never parse arbitrary content recursively without a budget. |
| Output | Up to 1 MiB for clipboard and 16 MiB encoded per download. Cancel cleanly at the limit and suggest a filter. Never silently truncate a download. |

Render text through escaped text nodes. No raw HTML insertion, dynamic code generation, external URLs, executable links, rich embeds or inline document rendering. Isolate bidirectional text in labels. Indicate invisible control characters in identifiers and allow inspecting escaped text. Never interpret database bytes as CSS, HTML, JavaScript or worker source.

### SEC-05 · Copy and export

- Clipboard access is write-only and requires an explicit gesture. No background clipboard read or write. Warn before copying raw formula-like values. Clear internal selections on close without modifying the operating system clipboard.
- **CSV** defaults to spreadsheet-safe text. Escape all fields and headers with standard quoting and doubled quotes. Neutralize text beginning with formula markers such as =, +, - or @, including leading whitespace, tabs, line breaks, control characters and full-width equivalents. Preserve genuine typed numeric negatives. Apply similar handling to TSV, escaping embedded row and column separators. Clearly state that protective prefixes can change exported text and that spreadsheet interpretation varies. Prefer typed JSON for exact data.
- **JSON** provides a lossless typed envelope. A columns array preserves order and duplicate labels. Each row is an array of tagged cells. Integers use decimal strings, binary uses base64, null is explicit and special floats have documented text representations. Export full field values within the cap. If a type cannot round-trip, stop and explain.
- CSV may lose types. State how NULL, empty text and binary are represented before export. Default to an empty field for NULL, a quoted empty string for empty text and a `base64:` prefix for binary. Never claim CSV distinguishes all of these after import.
- Serialize in the worker. Hand completed bounded bytes to a local Blob download using a fixed safe name such as `query-result.json`. Never build a path from database content. Revoke the object URL after the browser accepts the download or on cancellation and cleanup.

<a id="performance"></a>

## 6. Performance specification

### PERF-01 · What “fast” means

Optimize time to the first useful rows, responsiveness during long work and predictable memory. Blood is an implementation choice. Only measured comparisons justify a speed claim.

| Metric | Target on reference desktop | Measurement |
| --- | --- | --- |
| Cold start | p95 ≤ 2.5 s | Navigation to Ready, empty HTTP cache, 50 Mbps down, 40 ms RTT, deployed static build |
| Warm start | p95 ≤ 800 ms | Cached assets to Ready, full engine initialized |
| Small file | p95 ≤ 250 ms | File selected to first 40 painted rows, 5 MiB snapshot |
| Large file | p95 ≤ 1.5 s | Same measurement on 100 MiB snapshot, indexed ordinary table |
| Object switch | p95 ≤ 120 ms | Activation to first rows for a previously opened table |
| Indexed lookup | p95 ≤ 100 ms | Commit filter to painted result, integer primary-key equality, 1 million rows |
| Grid scroll | p95 ≤ 20 ms per frame | 10-second sustained vertical and horizontal run on a 60 Hz display |
| Interaction | p95 ≤ 100 ms | Keyboard action to visible response during an active scan |
| Cancel | ≤ 250 ms | Stop action to job termination or worker disposal. Reopening measured separately. |
| Session memory | ≤ 512 MiB additional peak | 100 MiB fixture including worker, WASM, JS and grid. No sustained growth across 20 open/close cycles. |
| Asset transfer | ≤ 4 MiB compressed on cold load | Complete shipped shell, engine, worker, styles and sample. Report both compressed and raw sizes. |

### PERF-02 · Method and controls

- Reference desktop is an Apple M1 with 8 GB RAM or a documented equivalent on AC power. Record exact CPU, OS, browser, display, compiler, flags, commit, hosting region and dataset hashes. Test current stable Chrome, Edge, Firefox and Safari. Include Android Chrome and iOS Safari on named physical devices for constrained tests. Publish the actual tested matrix and lower supported limits for failed profiles.
- Generate fixed-seed 5, 25 and 100 MiB datasets with actual file sizes recorded. Include a one-million-row indexed narrow table, a wide table, repeated text, dates, nulls and uneven BLOB sizes. Test random seeks, filtering, file replacement and a forced scan. Benchmark 25 MiB on constrained devices with a 3 s first-row target and the same cancel target.
- Record at least 30 runs per timed release metric, median, p95, peak memory and failures. Keep cold, warm and already-open paths separate. Measure through the next painted frame, including data transfer. Do not omit out-of-memory failures. Use browser automation and local traces with synthetic data, never production instrumentation.
- Compare the same snapshot, query, result count, cache state, browser and hardware with a pinned upstream SQLite WASM baseline. Verify matching returned values before comparing timings. Publish slower cases too. Avoid universal “fastest” claims. Report a specific workload and reproducible result if earned.
- Keep scroll painting independent of database work. Coalesce viewport changes to animation frames. Limit mounted rows and columns to the viewport plus small overscan. Avoid per-cell listeners, repeated text measurement and layout reads after writes. Cancel obsolete jobs and skip rendering unchanged cells.

<a id="deployment"></a>

## 7. Static deployment on Cloudflare

### OPS-01 · Delivery architecture

Build in a pinned CI environment capable of compiling Blood to WASM. Publish the tested static output through Cloudflare Pages Direct Upload. Keep compiler and deployment credentials outside the browser. A dedicated project and origin avoid inherited scripts, storage and unrelated service workers.

1. Pin Blood, Blood Web, browser adapter sources, LLVM/WASM tooling and deploy tooling by version and integrity digest. Record the full lock state and licenses. Avoid unpinned install scripts in release jobs.
2. Produce a reproducible `dist/` containing static HTML, local icons, static CSS, an external content-hashed bootstrap bundle, embedded WASM bytes, trusted worker code, a tiny demo fixture, local help and `_headers`. Commit no user databases, secrets, private source maps, test captures or development servers. Static files only.
3. **Strict network design.** Package the WASM and worker bytes as build-generated constants in a same-origin external script loaded at boot. Instantiate WASM from bytes. Construct the dedicated worker from a fixed reviewed bundle using a Blob URL. Revoke it after worker initialization. Never interpolate user content or concatenate file bytes into code. Retain only the trusted static bytes for future worker creation. Do not fetch WASM at runtime with the policy below. Verify that the pinned framework loader supports this packaging or adapt its host layer before shipping.
4. Preload all required resources, including the sample, before enabling file access. No lazy imports, CDN assets, external source maps or live development sockets in production. Ensure dynamic grid sizing uses safe CSSOM property assignment or prebuilt classes compatible with the policy. If CSP breaks the app, fix the build path. Do not add broad eval or inline exceptions.
5. Disable Cloudflare Web Analytics, browser insights, third-party tag managers, script rewriting, automatic resource hints and injected challenges on the viewing origin where configurable. Review response headers, including network error reporting, as well as the delivered HTML. Do not send CSP reports containing private material. Verify preview and production independently.
6. Revalidate HTML on navigation and cache only versioned static assets for long periods. Use HTTPS. Check every asset against the current Pages file limit. Verify MIME types, no cross-origin dependencies, no unexpected redirects, no runtime API endpoints and no injected scripts. Disable repository preview builds from untrusted code on the production origin.

### OPS-02 · Starting response headers

Place this candidate in the static output's `_headers` file. It is a testable configuration for the embedded-byte build above. Verify effective headers on the live origin. Keep the CSP on a single line in the file.

```text
/*
  Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src blob:; style-src 'self'; img-src 'self'; font-src 'none'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; frame-ancestors 'none'; manifest-src 'none'; media-src 'none'
  Referrer-Policy: no-referrer
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), clipboard-read=()
  Cross-Origin-Opener-Policy: same-origin
  Cross-Origin-Resource-Policy: same-origin
  X-DNS-Prefetch-Control: off

/
  Cache-Control: no-cache

/assets/*
  Cache-Control: public, max-age=31536000, immutable
```

Only fingerprinted assets belong under `/assets/`. Verify that each new deployment serves the matching app shell and bundle. The WASM allowance supports binary compilation without permitting arbitrary JavaScript eval. Restrict Blob workers to immutable build content. CSP alone cannot block every outbound path, particularly navigation and allowed same-origin resource loads. Review all URL sinks and test every workflow with network capture.

### OPS-03 · Release and rollback

Run the same immutable artifact on an isolated preview origin, verify headers, boot offline-after-ready, query, export and teardown, then publish that artifact to production. Use a narrowly scoped CI deploy token, protected release branch, reviewed dependency changes and signed release notes with artifact hashes. Test preview builds only with synthetic fixtures. Smoke-test the deployed production URL with the sample.

If a build leaks data, mishandles read-only enforcement or returns wrong results, stop distribution, roll back to a verified artifact or deploy a static maintenance page. Document the affected versions and advise users of an already-open compromised release to close the tab. A deployment cannot forcibly replace a running local session.

<a id="tests"></a>

## 8. Release acceptance suite

### 8.1 Deterministic sample

Generate **Bookshop** using upstream SQLite outside the product. Bundle the verified standalone file with the app. Keep a generator and expected results in the repository. The SQL below is test setup only and never runs in the viewer.

```sql
PRAGMA journal_mode = DELETE;
PRAGMA foreign_keys = ON;
CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER REFERENCES customers(id),
  total_cents INTEGER NOT NULL,
  note TEXT
);
CREATE INDEX orders_by_customer ON orders(customer_id);
INSERT INTO customers VALUES (17, 'Mira Shah'), (18, 'Alex Chen');
INSERT INTO orders VALUES
  (1041, 18, 750, ''),
  (1042, 17, 2499, NULL),
  (1043, 17, 1250, 'Gift wrap');
```

Use this read-only query for the demo and cross-engine test.

```sql
SELECT c.name, COUNT(*) AS orders, SUM(o.total_cents) AS cents
FROM customers AS c
JOIN orders AS o ON c.id = o.customer_id
GROUP BY c.id, c.name
ORDER BY cents DESC, c.id;
```

Expected results in order are **Mira Shah · 2 · 3749** and **Alex Chen · 1 · 750**. Filtering order 1042 shows a NULL note. Order 1041 has empty text. The related customer for 1042 is Mira Shah.

### 8.2 Required evidence

| Test | Requirements | Given / action | Required outcome |
| --- | --- | --- | --- |
| T01 | UX-01, DB-01 | Launch with a clean browser, wait for Ready, disconnect, open Bookshop and a second local snapshot in sequence | Entire flow works offline after boot, no signup, no server request. |
| T02 | UX-02–05 | Find order 1042, inspect customer 17, return twice | Correct customer, then original record, then original focused grid cell. Filter, sort and scroll preserved. |
| T03 | UX-06–07 | Open table definition, run demo SQL, change text, run malformed SQL | Correct schema and ordered rows. Error is local and prior results clearly identified. |
| T04 | SEC-03 | Exercise write, schema, attachment, multi-statement, hidden mutation, disallowed function and unsupported view fixtures | All blocked before effects. Read queries containing quoted semicolons still work. Source hash unchanged after every path. |
| T05 | SEC-01–02, OPS-02 | Use unique synthetic markers in filename, schema, draft, data and errors. Observe requests, worker events, navigation, console and storage through close and back navigation. | No post-ready app requests, including same-origin. No leaked markers, private URLs, reports, retained data or restored file. Repeat online and offline. |
| T06 | DB-01, UX-10 | Supply empty, truncated, encrypted, WAL, sidecar, oversize, non-SQLite and unsupported-feature fixtures | Clear refusals or explicit unsupported objects. No changes or unbounded retry. |
| T07 | DB-03–04 | Compare reference results for signed 64-bit extrema, NULL, empty text, BLOBs, Unicode, composite keys, duplicate names, quoted identifiers, WITHOUT ROWID, views and custom collations | Supported results are exact. Unsupported cases are visibly unavailable. No skipped or repeated rows across page boundaries. |
| T08 | SEC-04, PERF-01 | Run an expensive scan, cancel, replace the file and deliver a delayed response from the old worker | Responsive controls. Timely stop. No stale result appears in the new session. |
| T09 | SEC-04–05 | Use script-like text, URL-like values, control characters, formula-like text, commas, quotes and newlines in cells and headings | No execution or requests. Safe spreadsheet output, documented differences and exact typed JSON round-trip. |
| T10 | UX-08, SEC-05 | Export a sorted filtered table spanning multiple pages, then a limited query and an oversized selection | Correct source, order and full eligible rows. Warnings for partial results. No silent loss. |
| T11 | UX-09, design | Complete demo using keyboard, screen reader, touch, reduced motion, zoom and both themes | Visible focus, correct announcements and accessible alternatives. Review screenshot matrix. |
| T12 | PERF-01–02 | Run reference suite and 20 open/close cycles | Record timing and memory evidence. Fix regressions or document a narrower tested support envelope before release. |
| T13 | OPS-01–03 | Inspect deployed HTML, response headers, static files, CSP behavior and rollback artifact | Only reviewed resources load. No injection, runtime backend, broad CSP exceptions or private artifacts. |
| T14 | DB-02, SEC-02 | Review compiled bridge, source dependencies and available browser capabilities | Blood owns product logic. Host code limited to documented browser transport and rendering. No external services. |
| T15 | UX-03–04, UX-08 | Test literal wildcard search, null filters, database-wide caps, cancelled scans, rapid switching and an empty result | Filters apply across the dataset. Partial results and skipped objects identified. Old work cannot overwrite new state. |

### 8.3 Test strategy

- Unit-test Blood state transitions, SQL policy, quoting, value encoding, viewport math, export escaping and cleanup. Property-test round trips for typed cells and mixed Unicode.
- Differential-test supported cases against the upstream SQLite CLI. Use a separate offline test process. Never package the reference engine into the product.
- Use browser automation across Chromium, Firefox and WebKit plus real Safari and phone tests. Capture network activity for documents and workers, attempted blocked requests, browser permissions, storage and rendered accessibility trees. Avoid sending fixtures or traces to cloud test services.
- Review the public repository for accidentally committed databases, production user captures, credentials, crash dumps and dynamic downloads. Release reports use synthetic fixtures only.

<a id="delivery"></a>

## 9. Implementation order and definition of done

| Milestone | Deliverable | Exit condition |
| --- | --- | --- |
| M0 · Engine proof | Pinned build, sample, browser worker, static loader and read-only proof | DB-01 evidence, exact integer round trip, cancellation and strict CSP verified. |
| M1 · First usable viewer | Start screen, picker, explorer, grid, structure, close and error handling | T01, T06, core T07 and initial T05 pass. No private data leaves the session. |
| M2 · Investigation workflow | Sorting, filtering, search, inspector, relationship navigation, commands and adaptive layout | T02, T11 and T15 pass on representative browsers. |
| M3 · Query and export | Authorized SQL, results, history, copy and export | T03, T04 and T08–T10 pass. |
| M4 · Public release | Visual polish, performance report, security review, static deployment, README and reproducible build | All T01–T15 pass, support matrix published, no unresolved data loss, egress, freeze or read-only failures. |

**Repository deliverables** include a README with local build and run instructions, exact toolchain pins, source and dependency licenses, architecture notes, threat model, privacy statement, compatibility matrix, sample generator, test commands, benchmark report, deployment and rollback steps, and SECURITY.md with private reporting guidance.

**Change control.** Maintain a short implementation checklist keyed to the IDs in this spec. Each merge records which requirement changed, evidence and unresolved limitations. Keep preview features visibly labeled. Do not remove a privacy or correctness test to improve a benchmark.

**Deferred ideas.** A visual relationship map, table and index storage breakdown, query plan view, snapshot comparison, multiple local tabs and installable offline launch are possible follow-ups. Each requires a separate performance and privacy review. Editing, remote database connections, data sync, authentication and general spreadsheet or BI features remain outside this viewer's scope.

<a id="references"></a>

## 10. Primary implementation references

Check the documentation against the exact build pins. Upstream SQLite guidance describes the behavior to test. It does not establish that bsqlite exposes identical controls.

- [Blood repository and pre-alpha caveats](https://github.com/anomalyco/blood) · [Package capabilities](https://github.com/anomalyco/blood/blob/dev/pkg/README.md) · [Blood Web and browser adapters](https://github.com/anomalyco/blood-web)
- [SQLite database file format](https://www.sqlite.org/fileformat.html) · [Write-ahead logging](https://www.sqlite.org/wal.html) · [Handling untrusted databases and SQL](https://www.sqlite.org/security.html)
- [Cloudflare Pages static headers](https://developers.cloudflare.com/pages/configuration/headers/) · [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) · [Pages limits](https://developers.cloudflare.com/pages/platform/limits/) · [Pages Analytics](https://developers.cloudflare.com/pages/how-to/web-analytics/)
- [CSP script sources and WASM](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src) · [Connection restrictions](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/connect-src) · [Worker restrictions](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src)
- [OWASP CSV injection guidance](https://owasp.org/www-community/attacks/CSV_Injection) · [WAI-ARIA interactive grid pattern](https://www.w3.org/WAI/ARIA/apg/patterns/grid/) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

