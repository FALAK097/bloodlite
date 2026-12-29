# Local benchmark evidence

Measured on commit 1c31c27 on a shared AMD EPYC 9V74 Linux VM, Debian 13, kernel 6.18.64, 2 logical CPUs of quota and 8 GiB memory limit. Headless Chromium 156.0.8078.79, 1440 × 900, loopback HTTP. Blood 0.0.26 with release bsqlite.cabi, size-optimized Blood Web and LLVM 19.1.7. See [build pins](bootstrap.sh).

## Browser measurements

Each row has 30 samples in milliseconds. The median averages the middle pair. P95 is sample 29 after sorting. Raw timings and the SQLite fixture hash are in [benchmark.json](benchmark.json).

| Operation | Median | P95 |
| --- | ---: | ---: |
| Repeated navigation to enabled controls | 522.35 | 631.00 |
| Open 5,210,112 bytes and show 100 rows | 64.65 | 97.80 |
| Filter on indexed id 1042 | 45.65 | 46.40 |
| Return to opening screen | 32.10 | 32.50 |
| Cancel dispatched sort to worker close event | 7.44 | 17.53 |

The browser suite uses synthetic records with uneven binary fields, dates, repeated text and nulls. Opening starts at the file change event, excluding the OS picker. Open, lookup and close wait for DOM state and two animation frames. Startup includes automation overhead and repeated navigation with revalidation in one browser context. It does not establish cold or warm Cloudflare timings. Total artifact bytes excluding _headers were 7,760,969 raw and 2,949,905 individually gzip-compressed.

**T08 remains open.** Chromium took 2,010.4 ms to report disposal during an independent five-second CPU loop injected into the worker by the test harness. The target is 250 ms. Recovery passed. Run python3 test.py --release to enforce this gate. The short sort test requests cancellation 1 ms after dispatch, checks that the UI is busy and observes the worker close event. The first attempt at 5 ms encountered an already completed sort. This measures cancellation of a pending operation and cannot prove where execution was inside WASM.

## Upstream comparison

[Raw data](baseline/report.json) from Node v24.22.3, pinned upstream SQLite WASM 3.55.0, same snapshot, same SQL and parameters. Five warmups followed by 30 alternating-order pairs. Both engines use a memory copy. Timings include each adapter's value conversion and exclude file opening, UI and browser workers. The harness compares every returned row, representing blobs by length. The page workload requests 101 rows and exposes the first 100. Lookup returns one row. The forced literal scan returns no matches.

| Operation | Blood median | Blood p95 | SQLite median | SQLite p95 |
| --- | ---: | ---: | ---: | ---: |
| page | 0.564 | 5.095 | 0.714 | 3.358 |
| lookup | 0.069 | 0.103 | 0.071 | 0.102 |
| scan | 3.550 | 4.573 | 1.894 | 3.208 |

The median forced scan was slower in Blood. Binding and result conversion costs differ across adapters. These numbers do not establish a general speed advantage.

## Outstanding

The preview rejects 25 and 100 MiB inputs. Neither those datasets nor the million-row reference workload are supported performance claims. Peak memory, scrolling, physical phones, Safari, Firefox, Edge, bandwidth shaping and deployed origin performance remain unverified. This run is insufficient to clear the release gates.
