# Bloodlite workspace

Use trusted synthetic snapshots. This build keeps the Blood engine and Blood Web shell. It has no SQLite fallback or application backend. The engine owns the closed SELECT grammar; several UI features still live in JavaScript. A worker owns a single read-only database image and keeps an 8-page LRU result cache including SQL pages. The interface uses its own original stacked-pages Bloodlite mark recolored Blood red `#dc1f3a` in `icon.svg` and the header; Blood-lang.org is only inspiration for the dark ink + crimson/red palette, monospace type and sharp borders (ground `#191919` / sidebar `#202020`, Blood red `#dc1f3a`/`#ff4258`, no green/teal accents; see `style.css`).

## Command palette and navigation

Press **Ctrl/⌘ K** or click the wide header palette to search every table, column, tool and action. The header also has a GitHub icon link to https://github.com/FALAK097/bloodlite (`target="_blank"`, `rel="noopener"`) alongside the theme and help controls. The command palette replaces the old sidebar search, mobile Search button and bottom rail; **Schema map**, **Other objects**, **Search all**, **Database info** and **Compare snapshot** open as full-page workspace views with Back/Escape returning to the preserved grid state. Dropdowns and checkboxes are custom accessible components, with Hugeicons throughout.

## Navigation and selection

Collapse the sidebar with the header sidebar toggle or command palette **Toggle sidebar**; the collapsed state is saved in workspace state. Click the header database button to open the session database switcher (up to 8 opened files, in memory only and cleared on Close) or the command palette **Databases** group. Clicking outside any dialog closes it.

## Local persistence and restore

This build persists locally for convenience with **zero cloud upload** (`connect-src 'none'`, no backend or analytics):

- `localStorage` `bloodlite.theme` stores the theme preference (`auto`/`dark`/`light`); the header toggle is initialized from it and Dark is the default.
- `localStorage` `bloodlite.workspace` stores workspace UI state: current table, tab, per-table filter/sort/page/layout, SQL drafts/history/cursor draft and sidebar collapsed.
- IndexedDB `bloodlite-local`, store `kv`, key `snapshot` stores the current database snapshot as a File/Blob (or `{demo:true}` for the bundled demo, regenerated from embedded bytes). User files remain only in this browser's local IndexedDB.

Refreshing or reopening restores the current snapshot and workspace. **Close database** clears `bloodlite.workspace` and the snapshot record and terminates workers; only `bloodlite.theme` remains. Session database switcher entries are memory-only (the persisted snapshot covers the current database only). No cookies, `sessionStorage`, Cache API, OPFS, saved file handles or service worker are used. Tradeoff: data remains in this browser profile until Close or clearing site data, and is not encrypted or synced.

On compact screens open **Tables** and choose a table; use the header command palette (Ctrl/⌘ K) to jump to any table, column or action. Use **Hide editor** to give SQL results more space. The editor collapses automatically after a successful query with rows on short, narrow screens.

Focus a grid cell and use arrows, Home, End or Page Up and Page Down. Hold Shift to extend a rectangle, including cells outside the viewport. Ctrl/⌘ C copies the selection as tab-separated values. Ctrl/⌘ A inside the grid selects the current page.

## Try it with Bookshop

1. Open the sample (Bookshop tables plus a 1,000,000-row `records` table), choose **SQL**, and run the example join. Open another query with **Query**.
2. Paste this statement and press Ctrl/⌘ Enter.

```sql
WITH spend AS (
  SELECT customer_id, SUM(total_cents) AS cents
  FROM orders
  GROUP BY customer_id
)
SELECT c.name, s.cents
FROM customers AS c
JOIN spend AS s ON c.id = s.customer_id
ORDER BY s.cents DESC;
```

3. Choose **Explore** to see frequencies on the current page. Choose **History** to restore a successful statement without executing it.
4. Open **Schema map**. Search for customer_id and follow the arrow to customers. **Search all** for Gift wrap to jump to the matching order.
5. Double-click a cell to inspect the row. Shift-click two endpoints to select a rectangular range. Click a row number for the full visible record. Ctrl/⌘ A in the grid selects the current page. Copy uses spreadsheet-protected tab-separated values and flattens line breaks.

## Scope and safeguards

| Area | Available now | Boundaries |
|---|---|---|
| Query editor | 12 drafts, SQL highlighting, line numbers, active line, Ln/Col indicator, bracket matching, multi-line Tab/Shift+Tab, Enter auto-indent, simple Tab completion, identifier insertion, run selection, last 20 successful queries, clear history | One SELECT per run. 8,192 characters, bounded token count and nesting. Drafts/history persist locally in workspace state; Close database clears drafts/history and snapshot (only the theme preference remains). |
| Demo | Bundled Bookshop data plus a deterministic 1,000,000-row `records` table, embedded gzip-compressed and unpacked locally | Synthetic data only; generated outside the product. |
| Query language | Explicit AS aliases, up to four INNER or LEFT joins per SELECT, one non-recursive CTE, IN subqueries, grouping, ordering, selected aggregates, window and JSON functions | Only supported ordinary tables and permitted expressions. No arbitrary SQL, comments, PRAGMA, EXPLAIN, writes, user functions or extensions. Engine and grammar errors can still reject valid SQLite syntax. |
| Visual builder | Choose a table, combine up to six predicates with AND or OR, choose sort order and inspect SQL before running | One condition group. Values are text literals. Manually edit for numeric literals. |
| Snapshots | Up to 100 MiB (verified opening a 103.6 MB file), 100 ordinary tables and 128 columns, subject to schema and page budgets. Reads the header then 1 MiB chunks into WASM | Full memory image, not a lazy file pager. 384 MiB linear memory maximum per worker. No journal recovery, encrypted databases or writes. |
| Grid | 100-row pages, jump to result, exact filtered row count, drag columns to reorder, resize, hide or pin, virtual rows and columns by default above 32 columns, cell and range copy | Virtualization stays within one page. Choose Columns → Render full page to mount all cells. The SQL tab caps results at 10,000. Add a deterministic ORDER BY for stable paging. |
| Search | Explicit case-insensitive substring search across supported tables. Matches text and numeric cells. One hit per row. Stop between batches | Up to 50,000 rows checked, 100 hits and 10 hits per table. Partial or skipped scans are labeled. No regex or index guarantees. |
| Inspection | DDL, relationships, table and column search, header information, page frequency meters, JSON preview, potential Unix timestamps, hex and binary downloads | Schema cards are navigable. No automatic full scans, query plan visualizer or database-wide profiling. Large cells over 4 KiB can cause page refusal. JSON preview can round numbers. |
| Comparison | Database info opens a second isolated worker. Table definitions compared as text. Matched tables support added, removed and changed record details | One comparison at a time. Record comparison requires identical DDL, one unique non-null primary key and at most 100 rows per table. Close the dialog to release the comparison. |
| Export | Bounded full query CSV and lossless typed JSON, current-page TSV, typed JSON Lines and Markdown, plus selected-rows CSV/TSV/typed JSON/JSON Lines | Full exports stop at 5,000 rows or 1 MiB and support INTEGER, REAL, TEXT, BLOB (base64) and NULL cells up to 4 KiB per cell. Page exports include hidden columns. Review before sharing. |
| Privacy | Offline operation after Ready, local workers, local on-device persistence only, zero cloud upload, Clear/Close clears workspace, drafts/history and snapshot (theme preference remains), no remote libraries or analytics | Data stays in this browser profile until Close or clearing site data; not encrypted or synced. No installed cache or service worker under the current specification. First visits need connectivity. No independent security audit. |

## Open work

The existing five-second watchdog still disposes of the session when a query stalls. Under the synthetic busy-worker test Chrome took about two seconds to report worker disposal. Graceful interruption without session loss remains open. Review the parser and generated schema paths before considering untrusted inputs.

Further post-launch work includes cooperative <250 ms cancellation preserving the session, a Blood-backed page reader for larger files, continuous scrolling across pages, streamed exports, broader read-only SQL with full semantic authorization, additional visualizations, multi-database tabs, accessibility and cross-browser/physical-mobile review, independent security audit and live Cloudflare measurements. Offline installation conflicts with the current v1 no-service-worker requirement. This is a feature-complete read-only preview without an independent security audit; CI runs the `Verify` workflow.

[Measured performance and raw results](benchmarks/workspace-results/) · [Release checklist](STATUS.md) · [Security](SECURITY.md)
