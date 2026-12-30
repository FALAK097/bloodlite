# Reporting a security issue

Use **Security → Report a vulnerability** on the GitHub repository if enabled. If unavailable, open a blank public issue requesting a private reporting channel and omit vulnerability details. Include a commit identifier, browser version and minimal synthetic reproduction. Never attach a real database, SQL containing private values, access tokens or unredacted traces. Please avoid public disclosure until a fix or mitigation is available.

# Trust boundary

This is a pre-release viewer for trusted test data. A browser sandbox is insufficient assurance for an unreviewed database parser. Serve only reviewed builds on an isolated origin. The host sees normal HTTP requests. Browser extensions, synchronized clipboards, device backups, crash reports, the operating system and compromised deployments can expose data.

File input supplies a read-only File. A dedicated worker checks the header in Blood before reading the full snapshot. bsqlite opens an in-memory copy with the reader flag. The WASM module has no host imports. Neither the database nor any saved definition becomes executable JavaScript. The worker parses a restricted SELECT dialect and reconstructs SQL. The Blood adapter checks the engine-reported read-only flag, column count and parameter count before execution. The connection is reader-only. The parser, engine and schema checks have not received an independent security audit. Use synthetic trusted files only. The CSP restricts network connections and framing. It does not by itself prevent navigation or all same-origin requests.

Only a pristine worker created at boot can be reused for the first open. Its four-entry browse cache belongs to a single immutable snapshot. Closing invalidates pending responses and terminates the worker. The UI drops references and clears session content. Physical memory erasure cannot be guaranteed. User-initiated copies and downloads remain outside the session. Do not rely on CSV escaping for exact interchange.
