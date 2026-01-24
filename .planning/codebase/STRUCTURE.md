# Codebase Structure

**Analysis Date:** 2026-01-24

## Directory Layout

```
StashPlexAgent.bundle/
├── Contents/                           # Plex plugin bundle structure (required)
│   ├── Code/
│   │   └── __init__.py                 # Main agent implementation (536 lines)
│   ├── DefaultPrefs.json                # User-configurable preferences
│   └── Info.plist                       # Plugin metadata and framework version
├── README.md                            # Installation and usage guide
└── .git/                                # Git repository

```

## Directory Purposes

**`Contents/`:**
- Purpose: Root directory for Plex plugin bundle; Plex looks for this exact structure
- Contains: All code and configuration files that make up the agent
- Key files: `Code/__init__.py`, `DefaultPrefs.json`, `Info.plist`
- Note: This directory name is required by Plex Media Server for plugin discovery

**`Contents/Code/`:**
- Purpose: Python code directory; Plex automatically imports `__init__.py` as the plugin module
- Contains: Single Python file with all agent logic
- Key files: `__init__.py`

## Key File Locations

**Entry Points:**
- `Contents/Code/__init__.py`: Main agent module. Plex calls `Start()`, `search()`, and `update()` methods.

**Configuration:**
- `Contents/DefaultPrefs.json`: Default preference values (32 options). Each preference has id, label, type (text/bool), and default value.
- `Contents/Info.plist`: Plugin bundle metadata. Declares agent class (`Agent`), framework version (`2`), executable name, bundle identifier.

**Core Logic:**
- `Contents/Code/__init__.py` contains all core functionality:
  - HTTP client layer: `HttpReq()` (GET queries), `HttpPost()` (GraphQL mutations)
  - Formatting layer: `FormattedTitle()` (template-based title construction)
  - Agent class: `StashPlexAgent` with `search()` and `update()` methods

**Documentation:**
- `README.md`: Installation instructions, feature overview, configuration guide, optional PlexSync plugin information

## Naming Conventions

**Files:**
- `__init__.py`: Required by Plex for Python module discovery
- `DefaultPrefs.json`: Exact name required by Plex for preferences
- `Info.plist`: Exact name required by Plex for bundle metadata
- `README.md`: Documentation only, not loaded by Plex

**Directories:**
- `Contents/`: Required structure for Plex bundles (case-sensitive)
- `Code/`: Required directory name (Plex convention)
- `StashPlexAgent.bundle`: Bundle root must end with `.bundle` suffix

**Functions:**
- `Start()`, `ValidatePrefs()`: Plex framework callbacks (required names)
- `search()`, `update()`: Plex agent protocol methods (required names/signatures)
- `HttpReq()`, `HttpPost()`: HTTP utility functions (internal naming convention)
- `FormattedTitle()`: Template formatting utility (descriptive)

**Variables:**
- `preference`: Maps to `Prefs` (Plex built-in)
- `DEBUG`: Boolean from preferences, used to control logging verbosity
- `connectstring`: URL template for GraphQL endpoint
- `query`: GraphQL query string before URL encoding
- `api_string`: API key parameter string
- `metadata`, `media`, `results`: Plex framework objects (required parameter names)

**Preferences (in DefaultPrefs.json):**
- Connection: `Hostname`, `Port`, `UseHTTPS`, `APIKey`
- Search: `UseFullMediaPath`
- Title: `UseFormattedTitle`, `TitleFormat`, `RemovePerformerFromTitle`
- Collections: `CreateSiteCollectionTags`, `CreateStudioCollectionTags`, `CreateMovieCollectionTags`, `CreatePerformerCollectionTags`, `CreateRatingTags`
- Customization: All collection-related preferences have `CustomXXX` boolean + `PrefixXXX` text pairs
- Tags: `IgnoreTags`, `CreateTagCollectionTags`, `AppendPerformerTags`, `CreateAllTagCollectionTags`
- Filtering: `RequireOrganized`, `RequireURL`, `RequireStashID`
- Images: `IncludeGalleryImages`, `SortGalleryImages`
- Sync: `SaveUserRatings`, `AddPlexURL`, `OrganizedCollectionTagName`
- Debug: `debug`

## Where to Add New Code

**New Feature - Metadata Field Population:**
- Primary code: Add logic in `StashPlexAgent.update()` method (currently lines 232-535)
- Pattern: Query field from Stash response data (`data['field_name']`), validate with null check, assign to metadata object
- Example: Lines 257-260 show pattern for rating: get value, validate, set metadata.rating
- Test location: Would require Plex test framework (not currently used)

**New HTTP Endpoint Interaction:**
- Implementation: Create new query string in `__init__.py`, call `HttpReq()` or `HttpPost()` with query
- Example: `HttpReq()` is used for read queries (lines 169), `HttpPost()` for mutations (line 530)
- Must append API key from `Prefs['APIKey']` if configured
- Must build URL from `Prefs['Hostname']` and `Prefs['Port']` with protocol from `Prefs['UseHTTPS']`

**New Configuration Option:**
- Add entry to `Contents/DefaultPrefs.json`: id, label, type (text/bool), default value
- Reference in code: `Prefs['id_name']` to read preference value
- Pattern: Lines 106-110 show tag filtering example using comma-separated preference
- Lines 334-340 show boolean+text preference pair for custom prefix options

**New Collection Tag Generation:**
- Pattern: Follow structure in lines 331-401 (CreateSiteCollectionTags section)
- Template: Check if data exists, build tag string with optional prefix, wrap in try/except
- Prefix pattern: Check `Prefs['CustomXXX']` boolean, if true use `Prefs['PrefixXXX']` text, else empty string
- Debug logging: Add `if DEBUG: Log("message")` before attempting to add tag

**New GraphQL Query:**
- Location: Add query string in `search()` or `update()` method
- Pattern: Use triple-quoted raw strings (r"""query{...}""") to avoid escape issues
- Placeholders: Use `<PLACEHOLDER>` in template, replace with `.replace("<PLACEHOLDER>", value)`
- URL encoding: Apply `urllib2.quote()` to filename values, escape quotes with backslashes
- Response: Access via `response['data']['operationName']['field']` structure

**Utilities/Helpers:**
- Shared string utilities: Add to module level or inside relevant function
- Example: `remove_prefix()` function is defined inside `FormattedTitle()` (lines 82-85) since only used there
- Consider moving to module level if reused across multiple functions

## Special Directories

**`.git/`:**
- Purpose: Git repository history
- Generated: Yes (git repository)
- Committed: Yes
- Contains: Complete commit history of the project

**`Contents/`:**
- Purpose: Plex plugin bundle structure
- Generated: No (manually created)
- Committed: Yes
- Note: This is the required structure for all Plex plugins; Plex Media Server expects exactly this layout

## Module Organization

**Single Module Design:**
- All code lives in `Contents/Code/__init__.py` (536 lines)
- No separate modules or sub-packages
- Plex framework limitation: Plugins must be single entry point, importing dependencies requires bundling

**Import Structure:**
- Line 1: Standard library imports: `os`, `urllib`, `urllib2`, `json`
- Line 2: External library: `dateutil.parser as dateparser`
- Line 3: Standard library: `copy`
- Lines 6-11: Initialize preferences and debug flag
- Lines 13-20: Plex framework hooks
- Lines 22-73: HTTP communication utilities
- Lines 75-143: Title formatting utility
- Lines 146-535: Agent class implementation

**Plex Framework Dependencies (implicit via built-ins):**
- `Agent`: Base class for agents
- `Prefs`: Preference access
- `HTTP`: HTTP request utilities
- `JSON`: JSON parsing
- `String`: String utilities (unquote)
- `Locale`: Language constants
- `Proxy`: Image proxy handling
- `MetadataSearchResult`: Search result objects
- `Log`: Logging function

## Preference System

**Preference Storage:**
- Preferences stored in `Contents/DefaultPrefs.json` with default values
- User can override defaults through Plex UI (Admin > Agents > Stash Plex Agent)
- Accessed via `Prefs['id']` throughout code
- Example usage: `Prefs['Hostname']` (line 34), `Prefs['debug']` (line 7), `Prefs['APIKey']` (line 26)

**Preference Groups (Logical Organization):**
1. **Connection Settings**: Hostname, Port, UseHTTPS, APIKey
2. **Query Mode**: UseFullMediaPath (full path vs filename matching)
3. **Title Formatting**: UseFormattedTitle, TitleFormat, RemovePerformerFromTitle
4. **Collection Creation**: Multiple Create*CollectionTags preferences
5. **Collection Customization**: Custom*CollectionPrefix, Prefix*CollectionTags pairs
6. **Tag Handling**: IgnoreTags, CreateTagCollectionTags, AppendPerformerTags, CreateAllTagCollectionTags
7. **Validation Rules**: RequireOrganized, RequireURL, RequireStashID
8. **Image Processing**: IncludeGalleryImages, SortGalleryImages
9. **Bidirectional Sync**: SaveUserRatings, AddPlexURL
10. **Debug**: debug flag

---

*Structure analysis: 2026-01-24*
