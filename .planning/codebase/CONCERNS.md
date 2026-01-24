# Codebase Concerns

**Analysis Date:** 2026-01-24

## Tech Debt

**Deprecated Python 2 Syntax:**
- Issue: Code uses Python 2 imports and libraries (`urllib`, `urllib2`) which are incompatible with Python 3
- Files: `Contents/Code/__init__.py`
- Impact: Plugin cannot run on Python 3 environments; hard maintenance ceiling for future development
- Fix approach: Port to Python 3 by replacing `urllib2` with `urllib.request`, `urllib` with `urllib.parse`, and updating string encoding patterns

**Broad Exception Handling:**
- Issue: Many bare `except:` clauses with no exception type or logging (lines 223, 267, 346, 369, 384, 399, 427, 434, 450, 452, 471, 523)
- Files: `Contents/Code/__init__.py` (lines 221-225, 265-268, 342-347, 364-370, 380-385, 395-400, 416-453, 458-472, 479-524)
- Impact: Silent failures hide bugs, network issues, malformed data, or permission problems; no visibility into what went wrong during metadata sync
- Fix approach: Replace bare `except:` with specific exception types and add logging to understand failure modes

**Retry Logic Without Backoff:**
- Issue: `HttpReq()` and `HttpPost()` functions (lines 22-73) retry immediately on failure with no delay or exponential backoff
- Files: `Contents/Code/__init__.py` (lines 22-42, 44-73)
- Impact: Network timeouts or rate-limited Stash instances will hammer the API; cascading failures under load
- Fix approach: Add configurable delay and exponential backoff to retry logic; respect HTTP 429 responses

**Missing Null Safety Checks:**
- Issue: Frequent unsafe property access assuming nested objects exist without validation (e.g., line 358 `data["studio"]["parent_studio"]["name"]`, line 505 `image["file"]["height"]`)
- Files: `Contents/Code/__init__.py` (multiple locations)
- Impact: KeyError exceptions when Stash returns incomplete data structures; silent failures or crashes
- Fix approach: Add defensive `.get()` calls with sensible defaults throughout data access

## Known Bugs

**Loop Iterator Mutation Bug (Line 100-114):**
- Symptoms: Off-by-one error in performer filtering loop; last performer never checked
- Files: `Contents/Code/__init__.py` (line 100)
- Trigger: When `FormattedTitle()` is called with performers that have no name or ignored tags
- Workaround: Manually edit title in Plex to remove unfiltered performers
- Root cause: Loop uses `range(len(performers)-1)` instead of `range(len(performers))`, skipping the last element
- Fix approach: Remove the `-1` from range, and don't mutate list while iterating; collect indices to remove instead

**Logical Error in Performer Filter (Line 103):**
- Symptoms: Performers without names may not be filtered correctly due to operator precedence
- Files: `Contents/Code/__init__.py` (line 103)
- Trigger: Performer with `name` key present but value is `None`
- Code: `if 'name' in performer and performer['name'] is None or performer['name'] == u'':`
- Issue: Operator precedence causes this to evaluate as `('name' in performer and performer['name'] is None) or (performer['name'] == u'')` - second part fails if 'name' key missing
- Fix approach: Add parentheses for clarity and use helper function for null/empty checks

**List Mutation During Iteration (Lines 104, 113):**
- Symptoms: Removing items from `performers` list while iterating causes skipped items and index issues
- Files: `Contents/Code/__init__.py` (lines 96-115)
- Trigger: Any scene with performers that have empty names or ignored tags
- Workaround: None - metadata may be silently corrupted
- Fix approach: Build new filtered list instead of mutating during iteration

**GraphQL Query Escaping Issues:**
- Symptoms: Filenames with special characters may break GraphQL queries or be mismatched
- Files: `Contents/Code/__init__.py` (lines 127-173)
- Trigger: Filename with quotes, backslashes, or GraphQL special characters
- Current approach: Uses `urllib2.quote()` and string replacement for quotes, but GraphQL escaping may be incomplete
- Fix approach: Use proper GraphQL escaping library or prepared queries

## Security Considerations

**API Key Exposure in Logs:**
- Risk: Debug logging includes full connection URLs with API keys in plaintext (lines 24, 36, 46, 66)
- Files: `Contents/Code/__init__.py` (lines 24, 36, 46, 66, 67, 286, 311)
- Current mitigation: Debug mode is optional, not enabled by default
- Recommendations: Redact API keys before logging; use structured logging with filtered fields

**Hardcoded Plex Token Access:**
- Risk: Line 274 reads `PLEXTOKEN` from environment without validation; token used in unencrypted HTTP requests if HTTPS not enabled
- Files: `Contents/Code/__init__.py` (line 274)
- Impact: If plugin runs with debug logging, token could be exposed; HTTP connections transmit token in plaintext
- Current mitigation: Token only accessed when `SaveUserRatings` is enabled (user opt-in)
- Recommendations: Always use HTTPS for Plex requests, add validation for token presence, sanitize from logs

**GraphQL Query Injection Risk:**
- Risk: Filename values are URL-encoded but directly interpolated into GraphQL queries (line 168)
- Files: `Contents/Code/__init__.py` (lines 161-173)
- Impact: Malicious filenames could potentially inject GraphQL query logic
- Current mitigation: Uses URL encoding and string escaping, but not GraphQL-specific
- Recommendations: Use GraphQL variable parameters instead of string interpolation; validate/sanitize filename input

**Unsafe HTTP Header Handling:**
- Risk: Headers set globally at module load time (line 18) - not thread-safe or request-specific
- Files: `Contents/Code/__init__.py` (line 18)
- Impact: Plex plugin is single-threaded but global state could cause issues if design changes
- Recommendations: Set headers per-request rather than globally

## Performance Bottlenecks

**N+1 GraphQL Queries for Detailed Information:**
- Problem: Initial search query (line 161-163) fetches limited data; update() function (line 189) fetches full scene again separately
- Files: `Contents/Code/__init__.py` (lines 155-182, 185-192)
- Cause: Two separate HTTP round-trips to Stash; no caching between search and update phases
- Improvement path: Cache search results, or fetch complete data in search phase and reuse in update

**Synchronous HTTP Calls Block Metadata Processing:**
- Problem: All HTTP requests to Stash are synchronous blocking calls (lines 33-42, 63-73, 288, 480, 513)
- Files: `Contents/Code/__init__.py` (lines 22-73, 185-535)
- Cause: Plex framework may have async capabilities, but plugin uses blocking I/O
- Impact: If Stash is slow (>1s response), Plex metadata processing stalls; cascades if multiple files being processed
- Improvement path: Profile Stash API latency; consider async HTTP if Plex framework supports it; add configurable timeouts

**Image Processing Without Caching:**
- Problem: Gallery images are fetched on every metadata update (lines 501-524), including images already cached
- Files: `Contents/Code/__init__.py` (lines 493-524)
- Cause: No cache invalidation strategy; no ETag or Last-Modified support
- Impact: Bandwidth waste, slow updates when galleries are large
- Improvement path: Add HTTP cache headers support, or track last sync timestamp to skip unchanged images

**Unbounded Image Array Processing:**
- Problem: All gallery images added to metadata without limit (line 517-521)
- Files: `Contents/Code/__init__.py` (lines 501-524)
- Cause: No pagination or limit on number of images processed
- Impact: If gallery has 100+ images, Plex metadata object becomes huge; performance degrades
- Improvement path: Add configurable limit on number of images; prioritize by date/rating

**No Rate Limiting or Backoff:**
- Problem: Bulk operations (scanning many files) make sequential unthrottled API calls to Stash
- Files: `Contents/Code/__init__.py` (search and update methods)
- Cause: No queue or rate-limiting mechanism between file scans
- Impact: Can overload Stash server when Plex scans large libraries
- Improvement path: Add configurable delay between requests, or bulk GraphQL mutations for batch updates

## Fragile Areas

**Title Formatting with Missing Data:**
- Files: `Contents/Code/__init__.py` (lines 78-143)
- Why fragile: `FormattedTitle()` assumes data structure exists with nested fields; any missing field causes error
  - Line 89: No null check before accessing `data['title']`
  - Line 93: No null check before accessing `data['date']`
  - Line 96: Copy then filter performers, but filter has bugs (loop range issue, mutation during iteration)
  - Line 124: No null check for `data['studio']['name']`
  - Line 127: `data["files"][0]` assumes files array is non-empty
- Safe modification: Add `.get()` calls with defaults; validate array sizes; use helper function to safely access nested paths
- Test coverage: No tests present for title formatting with incomplete or malformed data

**Collection Tag Generation:**
- Files: `Contents/Code/__init__.py` (lines 332-401)
- Why fragile: Nested try-except blocks with bare excepts; no logging of why collection add fails
  - Lines 342-347: Studio collection creation fails silently if name is None
  - Lines 364-370: Parent studio logic branches three ways but all paths attempt to add(site) without null check
  - Lines 380-400: Movie and performer collections have missing index bounds checks
- Safe modification: Validate parent studio exists before accessing; check prefix and name are non-empty; add logging
- Test coverage: No tests for collection generation with missing or null fields

**JSON Decoding Without Validation:**
- Files: `Contents/Code/__init__.py` (lines 288, 530)
- Why fragile: `JSON.ObjectFromString()` may return malformed or unexpected structure
  - Line 288: Plex API response structure assumed but not validated before accessing `['MediaContainer']['Metadata'][0]`
  - Line 290-298: Multiple nested dictionary accesses without `.get()` - any missing key causes crash
- Safe modification: Use `.get()` with defaults; add schema validation; handle HTTP errors separately from JSON errors
- Test coverage: No tests for malformed API responses

**Stash GraphQL Response Handling:**
- Files: `Contents/Code/__init__.py` (lines 169-172, 190-191)
- Why fragile: GraphQL errors not distinguished from successful responses
  - Line 172: Assumes `request['data']['findScenes']['scenes']` exists without checking for errors
  - Line 191: No check for GraphQL errors in response; assumes data exists
  - If query fails, code will crash with KeyError instead of failing gracefully
- Safe modification: Check for `response.get('errors')` first; log query errors; return empty results on error
- Test coverage: No tests for Stash API errors or network failures

## Scaling Limits

**GraphQL Query Complexity:**
- Current capacity: Single scene lookup via filename-based filtering
- Limit: If library has many scenes with similar filenames, result set could be large (no limit specified in query)
- Scaling path: Add LIMIT to GraphQL queries; implement pagination for large result sets; profile with >1000 scenes

**Memory Usage for Large Galleries:**
- Current capacity: All gallery images loaded into memory at once (line 501-524)
- Limit: If scene has 100+ gallery images, metadata object becomes very large; Plex may reject or slow down
- Scaling path: Implement image pagination; add configurable max images; lazy-load images

**No Batching or Batch Operations:**
- Current capacity: Each file scanned triggers separate search() and update() calls
- Limit: Scanning 1000 files = 2000 HTTP calls to Stash; at 500ms each = 16+ minutes
- Scaling path: Implement batch GraphQL queries for multiple scenes; use Stash subscriptions/webhooks instead of polling

**Environment Variable Dependency:**
- Current capacity: `os.environ['PLEXTOKEN']` must be set for rating sync to work
- Limit: Plex may not always set this in all execution contexts; Docker/containerized setups may not have it
- Scaling path: Make token access optional with fallback; add validation and error handling; document requirement

## Dependencies at Risk

**Python 2 Runtime:**
- Risk: Plugin requires Python 2; Python 2 reached end-of-life in January 2020
- Impact: Security vulnerabilities in Python 2 are not patched; cannot upgrade to newer Plex versions using Python 3+
- Migration plan: Port code to Python 3; test with Python 3.8+; verify Plex framework supports Python 3

**Plex Framework Stability:**
- Risk: Plugin uses Plex Plugin Framework v2 (Info.plist line 20); framework is not open source and may be deprecated
- Impact: Bug fixes, security patches, or API changes in Plex framework not under plugin control
- Current status: No recent framework updates evident; community may have abandoned this plugin type
- Migration plan: Monitor Plex GitHub and forums for framework updates; consider switching to official Plex metadata format (NFO) or Plex labs integration

**dateutil Library:**
- Risk: External dependency for date parsing (line 2); not explicitly listed in requirements
- Impact: If dateutil not available in Plex runtime, plugin fails at import time
- Current status: Likely bundled with Plex framework, but undocumented
- Migration plan: Verify dateutil is available; add fallback date parser; document runtime requirements

## Missing Critical Features

**Error Recovery and Retry UI:**
- Problem: When metadata sync fails (network error, Stash down, malformed data), plugin sets title to "ZZZFIXME" (line 229) - requires manual intervention
- Blocks: Users cannot easily re-sync metadata without manual Plex UI interaction
- Missing: Automatic retry mechanism, queue for failed syncs, admin UI to view/retry errors

**Logging and Diagnostics:**
- Problem: Debug logging exists but is opt-in; no error log exports or diagnostics tool
- Blocks: When issues occur, users must manually enable debug mode, reproduce, and share logs - time-consuming
- Missing: Permanent error log, diagnostics bundle, health check endpoint

**Selective Data Sync:**
- Problem: All metadata is synced together; no way to selectively update just ratings or collections
- Blocks: Users wanting to preserve manual Plex edits (e.g., custom descriptions) while syncing ratings must disable all updates
- Missing: Granular sync options per metadata field

**Conflict Resolution:**
- Problem: If user edits metadata in Plex while Stash is being updated, changes may be overwritten silently
- Blocks: No way to merge user edits with Stash metadata
- Missing: Conflict detection, merge strategy configuration, user notification on conflicts

## Test Coverage Gaps

**No Unit Tests:**
- What's not tested: Individual functions like `FormattedTitle()`, `HttpReq()`, `HttpPost()`, title formatting logic
- Files: `Contents/Code/__init__.py`
- Risk: Bugs in title formatting, HTTP handling, and data transformation go undetected until deployed to users
- Priority: **High** - Critical data transformation logic with no test coverage

**No Integration Tests:**
- What's not tested: Full search-to-update flow with real Stash instance, error scenarios (network timeout, invalid response, missing fields)
- Files: `Contents/Code/__init__.py` (search method lines 155-182, update method lines 185-535)
- Risk: Metadata corruption, silent failures, cascading errors in production environments
- Priority: **High** - Real-world behavior not validated

**No Error Case Testing:**
- What's not tested: Malformed GraphQL responses, network timeouts, missing performer/studio data, invalid dates, special characters in filenames
- Files: `Contents/Code/__init__.py` (lines 22-73, 155-535)
- Risk: Silent failures or crashes in edge cases; user experience degradation
- Priority: **High** - Data integrity depends on error handling

**No Regression Tests:**
- What's not tested: Previous bug fixes (loop range issue, list mutation) are not verified to stay fixed
- Files: `Contents/Code/__init__.py` (lines 100-114)
- Risk: Bugs can be reintroduced by future changes without detection
- Priority: **Medium** - Maintainability concern

**No Performance Tests:**
- What's not tested: Behavior under load (1000+ scenes), large gallery processing, slow Stash response times
- Files: `Contents/Code/__init__.py` (lines 493-524)
- Risk: Plugin may be unusable with large libraries; no way to catch performance regressions
- Priority: **Medium** - Scalability concern

---

*Concerns audit: 2026-01-24*
