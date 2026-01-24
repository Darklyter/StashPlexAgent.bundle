# Testing Patterns

**Analysis Date:** 2026-01-24

## Test Framework

**Status:** Not detected

**Runner:**
- No test framework installed (pytest, unittest, nose, etc.)
- No test runner configuration files found

**Test Files:**
- No test files detected in codebase
- No `tests/`, `test/`, or `spec/` directories found
- Pattern `*.test.py`, `*.spec.py` not present

**Coverage:**
- No coverage configuration detected (`.coveragerc`, `pytest-cov`, `coverage.py`)
- No coverage reporting tools configured

**Run Commands:**
```bash
# No test commands available
```

## Test File Organization

**Status:** Not applicable - no tests present

**Location:**
- Would follow Plex plugin convention: tests in separate `Tests/` directory or alongside code in `Contents/Code/`

**Naming:**
- Suggested pattern based on context: `test_stash_plex_agent.py`, `test_http_requests.py`

**Structure:**
- Not established in codebase

## Current Testing Approach

**Manual Testing Only:**
- Code relies on manual testing via Plex plugin loading
- No automated test suite
- No unit tests for utility functions
- No integration tests for API communication

**Debug Mode for Testing:**
- `DEBUG` preference flag exists (line 7, line 156 in search method, line 186 in update method)
- Enables verbose logging via `Log()` statements
- Used to inspect HTTP requests and responses:
  ```python
  if DEBUG:
      Log("Requesting: %s" % url)
      Log(connecttoken)
      Log(request)
  ```

## Code Characteristics Affecting Testability

**Hard to Test:**
- Heavy reliance on Plex Framework globals (Log, HTTP, JSON, Prefs, Proxy, String, Locale)
- Framework imports not explicitly declared - assumed provided by Plex environment
- Direct environment variable access: `os.environ['PLEXTOKEN']` (line 274) without abstraction
- Tight coupling to Plex API structures (metadata object, media object)
- Tight coupling to Stash GraphQL API responses
- Bare `except:` clauses catch all exceptions, obscuring failures (lines 223, 346, 369, 384, 399, 427, 435, 451, 452, 471, 491, 523)
- Global state: `preference`, `DEBUG` read at module level

**Easier to Test:**
- Utility functions like `FormattedTitle()` are relatively isolated (lines 78-143)
- `remove_prefix()` inner function has single responsibility (lines 82-85)
- Configuration preference reading is explicit via `Prefs['key']` dictionary access

## Missing Critical Test Coverage

**[Untested area]:**
- **HttpReq() and HttpPost():** Network requests and retry logic untested
  - Files: `Contents/Code/__init__.py` (lines 22-42, 44-73)
  - Risk: Retry logic, header formatting, error handling for network failures could break silently
  - Priority: High

**[Untested area]:**
- **FormattedTitle():** Title formatting with variable substitution untested
  - Files: `Contents/Code/__init__.py` (lines 78-143)
  - Risk: String formatting with missing fields, performer filtering, tag-based exclusion logic untested
  - Priority: High

**[Untested area]:**
- **Search matching logic:** Filename matching and scene discovery untested
  - Files: `Contents/Code/__init__.py` (lines 155-182 in search method)
  - Risk: File path handling, encoding issues, query construction untested
  - Priority: High

**[Untested area]:**
- **Metadata collection and preference logic:** Complex nested conditionals for collection tag creation untested
  - Files: `Contents/Code/__init__.py` (lines 331-401 for collection tag creation, lines 404-435 for tag/genre handling)
  - Risk: Conditional logic branches, preference combinations, edge cases untested
  - Priority: Medium

**[Untested area]:**
- **Rating synchronization:** Plex user rating sync logic untested
  - Files: `Contents/Code/__init__.py` (lines 269-324)
  - Risk: HTTP request construction, rating comparison, environment variable access untested
  - Priority: Medium

**[Untested area]:**
- **Gallery image handling:** Image orientation detection and metadata population untested
  - Files: `Contents/Code/__init__.py` (lines 493-523)
  - Risk: Image dimension comparison logic, orientation categorization untested
  - Priority: Low

## What Tests Would Look Like

**Hypothetical unit test structure** (based on testable patterns observed):

```python
# Test utility function (relatively isolated)
def test_formatted_title_with_performer():
    data = {
        'title': 'Test Scene',
        'performers': [{'name': 'Performer Name', 'tags': []}],
        'date': '2023-01-01',
        'studio': {'name': 'Studio Name'},
        'files': [{'path': '/path/to/file.mp4'}]
    }
    result = FormattedTitle(data, fallback_title='Fallback')
    assert 'Test Scene' in result

def test_formatted_title_removes_performer_prefix():
    data = {
        'title': 'Performer Name - Test Scene',
        'performers': [{'name': 'Performer Name', 'tags': []}],
        'date': '2023-01-01',
        'studio': {'name': 'Studio Name'},
        'files': [{'path': '/path/to/file.mp4'}]
    }
    # RemovePerformerFromTitle preference would be True
    result = FormattedTitle(data, fallback_title='Fallback')
    assert 'Test Scene' in result
    assert result.startswith('Performer Name')  # performer added by format string

def test_remove_prefix():
    # Inner function would need to be extracted to be testable
    assert remove_prefix("hello world", "hello ") == "world"
    assert remove_prefix("world", "hello") == "world"
```

## Mocking Needs

**Framework dependencies that would need mocking:**
- `Log()` - Plex logging function
- `HTTP.Request()` - Network requests
- `JSON.ObjectFromString()` - JSON parsing
- `Prefs` - Preference dictionary
- `os.environ` - Environment variables
- `String.Unquote()` - String utilities from Plex
- `MetadataSearchResult` - Plex search result object
- `Proxy.Media()` - Plex proxy object

**External API responses that would need mocking:**
- Stash GraphQL query responses (JSON structure)
- Plex API responses for rating sync
- HTTP responses for image requests

## Recommended Testing Strategy

**Phase 1: Minimal Setup**
- Extract testable utility functions into separate module
- Add type hints for better IDE support
- Create mock fixtures for Stash API responses

**Phase 2: Unit Tests**
- Test `FormattedTitle()` with various input combinations
- Test string prefix removal logic
- Test preference-based decision logic

**Phase 3: Integration Tests**
- Mock Plex Framework components
- Test HTTP request formation and retry logic
- Test response parsing and error handling

**Phase 4: Coverage Goals**
- Aim for 70%+ coverage of utility functions
- Focus on error paths and edge cases
- Test all preference combinations that affect behavior

---

*Testing analysis: 2026-01-24*
