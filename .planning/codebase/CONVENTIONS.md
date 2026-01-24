# Coding Conventions

**Analysis Date:** 2026-01-24

## Naming Patterns

**Files:**
- Single monolithic module: `Contents/Code/__init__.py`
- Configuration: `Contents/DefaultPrefs.json`, `Contents/Info.plist`
- Constants: Mixed use - some as uppercase module-level variables (e.g., `DEBUG`, `Prefs`)

**Functions:**
- camelCase for function names: `ValidatePrefs()`, `FormattedTitle()`, `HttpReq()`, `HttpPost()`
- Descriptive names: `FormattedTitle()`, `remove_prefix()` (inner function)
- Class methods use standard Python conventions: `search()`, `update()`

**Variables:**
- snake_case for local variables and parameters: `title_format`, `performer`, `api_string`, `ignore_tags`, `collection_tags`
- camelCase for class attributes and preference keys: `preference`, `DEBUG`, `Hostname`, `Port`, `APIKey`, `UseHTTPS`
- Preference keys use PascalCase: `UseFullMediaPath`, `UseFormattedTitle`, `RequireOrganized`, `CreateSiteCollectionTags`
- Loop variables: `idx`, `tag`, `genre`, `performer`, `model`, `gallery`, `image`, `movie`

**Types:**
- Type hints not used (Python 2 style codebase for Plex framework compatibility)
- Dictionary keys as strings
- Class name in PascalCase: `StashPlexAgent`

## Code Style

**Formatting:**
- Line length: Mixed, some lines exceed 100 characters (e.g., lines 189, 281-284, 529)
- String formatting: Mix of `%` operator and `.format()` method
  - `%` style: `Log("Requesting: %s" % url)` (line 24)
  - `.format()` style: `title_format.format(performer=performer, title=title, ...)` (lines 128-140)
- Indentation: 4 spaces (Python standard)
- No automated formatter detected (.prettierrc, black, autopep8 config not present)

**Linting:**
- No linting configuration detected (.pylintrc, flake8, pycodestyle config absent)
- Code has inconsistent style suggesting no active linting
- Bare `except:` clauses used throughout (lines 223, 346, 369, 384, 399, 427, 435, 451, 452, 471, 491, 523)

## Import Organization

**Order:**
1. Standard library imports (urllib, urllib2, json, os, dateutil)
2. Framework imports (implicit - Plex framework provides Log, HTTP, JSON, etc.)

**Actual pattern at top of file:**
```python
import os, urllib, urllib2, json
import dateutil.parser as dateparser
import copy
```

**Path Aliases:**
- Not used - direct imports

## Error Handling

**Patterns:**
- Try/except with generic exception catching for robustness (many bare `except:` blocks)
- Recursive retry logic: `HttpReq()` and `HttpPost()` functions implement manual retry with `retry=True` parameter
  - First attempt: `retry=True` (default)
  - Failure triggers second call with `retry=False`
  - If second call fails, exception raised (lines 22-42, 44-73)
- Silent exception handling: Many `except:` blocks follow with `pass` or `Log()` call (lines 223-224, 346-347, 369-370, 384-385, 399-400, 427-428, 435-436, 451, 452, 471-472, 491-492, 523)
- Graceful degradation: Failed operations don't halt execution, continue with next task

**Error logging:**
```python
try:
    # operation
except Exception as e:
    Log.Exception('Exception creating posters: %s' % str(e))
    pass
```

## Logging

**Framework:** Plex Framework `Log()` function (implicitly provided)

**Patterns:**
- Conditional logging based on `DEBUG` preference: `if DEBUG: Log(...)`
- Log messages include context: `Log("Requesting: %s" % url)` (line 24)
- Exception logging: `Log.Exception()` method used (line 490)
- Logging used for: API requests, debug info, operation confirmation, errors
- No structured logging, no log levels besides implicit exception logging

**Debug logging enabled:**
```python
DEBUG = preference['debug']
if DEBUG:
  Log('Agent debug logging is enabled!')
```

## Comments

**When to Comment:**
- Inline comments explain non-obvious logic (line 85: "# or whatever")
- TODO comments for future improvements (lines 76-77, 481-482)
- Explanatory comments for complex operations (lines 277: "inspired by https://...")
- Section comments divide code into logical areas (lines 75: "# set title with stash metadata")
- Commented-out code preserved for reference (lines 483-484: `#clear_posters(metadata)`)

**Comment style:**
- Single `#` for inline and block comments
- No docstrings detected (none of the functions have docstrings)
- Comments explaining "why" more than "what" (e.g., line 487-488 explains decision not to use art)

## Function Design

**Size:**
- Large functions (100+ lines): `FormattedTitle()` (lines 78-143), `update()` (lines 185-534)
- Medium functions (30-50 lines): `HttpReq()`, `HttpPost()`, `search()`
- Small utility functions: `ValidatePrefs()` (lines 13-14, empty), `remove_prefix()` (inner function)

**Parameters:**
- Default parameters used: `HttpReq(url, authenticate=True, retry=True)` (line 22)
- Named parameters when calling: `MetadataSearchResult(id=..., name=..., score=..., lang=...)`
- Optional parameters with sensible defaults

**Return Values:**
- Functions typically return single values or objects
- No explicit return statements in many cases (returns None implicitly)
- Void-like functions: `ValidatePrefs()`, `Start()`, class methods manipulate object state rather than returning values

## Module Design

**Exports:**
- Single module `__init__.py` contains all code
- Class `StashPlexAgent` is primary export (Agent.Movies subclass)
- Module-level functions available globally: `ValidatePrefs`, `Start`, `HttpReq`, `HttpPost`, `FormattedTitle`

**Barrel Files:**
- Not applicable - single monolithic module

## Conditional Logic Patterns

**Guard clauses:** Not used; nested if statements dominate (lines 195-213)

**Boolean negation inconsistency:**
- `if not data:` (line 226)
- `if not data["studio"] is None:` (line 254, double negative)
- `if "studio" in title_format:` (line 123, membership test preferred)

**Configuration checking:**
- Repeated pattern: `if Prefs['KeyName']: ... else: ...` throughout update method
- Guard conditions for requirements (lines 195-213): multi-level nested if/else for organized, URL, and stash ID checks

---

*Convention analysis: 2026-01-24*
