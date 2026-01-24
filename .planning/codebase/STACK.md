# Technology Stack

**Analysis Date:** 2026-01-24

## Languages

**Primary:**
- Python 2.7 - Plex Plugin Framework (legacy bundled runtime)

## Runtime

**Environment:**
- Plex Media Server Plugin Runtime (Plex Framework 2)
- Bundled within `.bundle` directory structure

**Package Manager:**
- Not applicable - Plex plugins use bundled dependencies
- Lockfile: Not applicable

## Frameworks

**Core:**
- Plex Framework 2 - Plugin framework for metadata agents
- Agent.Movies - Base class for Plex movie metadata agent in `Contents/Code/__init__.py`

**HTTP/Network:**
- Plex HTTP module - Built-in HTTP client for making requests
- urllib/urllib2 - Standard library for URL encoding and HTTP requests

## Key Dependencies

**Critical:**
- dateutil (dateutil.parser) - Date parsing for Stash scene dates
- json - JSON serialization/deserialization
- os - File path operations
- urllib/urllib2 - HTTP requests and URL encoding
- copy - Deep copying of Python objects

**Framework Integrations:**
- Plex.Agent - Agent class from Plex framework
- Plex.Locale - Localization support (English only currently)
- Plex.HTTP - HTTP client for external requests
- Plex.JSON - JSON parsing utility
- Plex.Log - Logging framework
- Plex.Prefs - Preference/configuration management
- Plex.Proxy - Media proxy for posters and artwork
- Plex.String - String utilities
- Plex.MetadataSearchResult - Search result wrapper

## Configuration

**Environment:**
- Configured via Plex plugin preferences interface
- Settings stored in `Contents/DefaultPrefs.json`
- All settings are user-configurable in Plex UI

**Default Preferences:**
- `Hostname` - Stash server hostname (default: 127.0.0.1)
- `Port` - Stash server port (default: 9999)
- `UseHTTPS` - Toggle HTTPS vs HTTP (default: false)
- `APIKey` - Stash API authentication key (default: empty)
- `UseFullMediaPath` - Query entire file path vs filename (default: false)
- `UseFormattedTitle` - Format scene titles with Stash metadata (default: false)
- `RemovePerformerFromTitle` - Remove performer names from title (default: true)
- `TitleFormat` - Custom title format template (default: "{performer} - {title}")
- `IncludeGalleryImages` - Include gallery images as posters (default: false)
- `SortGalleryImages` - Auto-sort gallery images by orientation (default: false)
- `AppendPerformerTags` - Include performer tags in scene genres (default: false)
- `IgnoreTags` - Stash tag IDs to exclude from import (default: 0)
- `CreateTagCollectionTags` - Tag IDs to create Plex collections from (default: 0)
- `AddOrganizedCollectionTag` - Auto-add organized content to collection (default: false)
- `OrganizedCollectionTagName` - Name for organized collection (default: "Organized")
- `CreateAllTagCollectionTags` - Create collections from all tags (default: false)
- `CreateSiteCollectionTags` - Auto-create site/studio collections (default: true)
- `CustomSiteCollectionPrefix` - Use custom prefix for site collections (default: true)
- `PrefixSiteCollectionTags` - Site collection prefix (default: "Site: ")
- `CreateStudioCollectionTags` - Auto-create studio parent collections (default: true)
- `UseSiteForStudioCollectionTags` - Use site name if studio undefined (default: false)
- `CustomStudioCollectionPrefix` - Use custom prefix for studio collections (default: true)
- `PrefixStudioCollectionTags` - Studio collection prefix (default: "Studio: ")
- `CreateMovieCollectionTags` - Auto-create movie collections (default: false)
- `PrefixMovieCollectionTags` - Movie collection prefix (default: "Movie: ")
- `CreatePerformerCollectionTags` - Auto-create performer/actor collections (default: false)
- `PrefixPerformerCollectionTags` - Performer collection prefix (default: "Actor: ")
- `CreateRatingTags` - Auto-create rating collections (default: false)
- `SaveUserRatings` - Sync Stash ratings to Plex user ratings (default: false)
- `RequireOrganized` - Only import organized content (default: false)
- `RequireURL` - Require scene URL for import (default: false)
- `RequireStashID` - Require Stash ID for import (default: false)
- `AddPlexURL` - Add Plex metadata ID back to Stash (default: false)
- `debug` - Enable debug logging (default: false)

**Build:**
- No build step - Plex Framework plugins are interpreted at runtime
- Info.plist in `Contents/Info.plist` defines plugin metadata

## Platform Requirements

**Development:**
- Plex Media Server (any version supporting Framework 2)
- .bundle directory structure required
- Text editor for Python code modification

**Production:**
- Plex Media Server (any recent version)
- Stash instance running with GraphQL API accessible
- Network connectivity between Plex server and Stash server
- Optional: PLEXTOKEN environment variable when syncing ratings back to Plex

---

*Stack analysis: 2026-01-24*
