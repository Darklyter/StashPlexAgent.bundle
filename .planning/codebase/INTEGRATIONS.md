# External Integrations

**Analysis Date:** 2026-01-24

## APIs & External Services

**Stash GraphQL API:**
- Service: Stash (adult content management system)
- What it's used for: Query and update scene metadata (title, date, performers, tags, galleries, ratings)
- SDK/Client: Custom HTTP wrapper (Plex HTTP module)
- Auth: API key (optional, passed via `apikey` query parameter)
- Endpoints:
  - HTTP/HTTPS POST to `{hostname}:{port}/graphql` (lines 60, 62 in `__init__.py`)
  - GraphQL queries for scene search and metadata retrieval (line 161-163, 189)
  - GraphQL mutations for updating scene URLs (line 529)

**Plex Media Server API:**
- Service: Plex Media Server (local metadata system)
- What it's used for: Update metadata, sync ratings, retrieve media identifiers
- SDK/Client: Custom HTTP wrapper (urllib/urllib2)
- Auth: X-Plex-Token via environment variable (PLEXTOKEN) or query parameter
- Endpoints:
  - Local only: `http://127.0.0.1:32400/library/metadata/{media_id}` (line 281)
  - Rating endpoint: `http://127.0.0.1:32400/:/rate` (line 307)
  - Environment variable required: `PLEXTOKEN` (line 274)

## Data Storage

**Databases:**
- None - This is a plugin that reads from external systems
- Stash connection: Custom HTTP to remote Stash GraphQL API

**File Storage:**
- Remote: Stash server hosts images and scene files
- Image paths retrieved from Stash API:
  - `data["paths"]["screenshot"]` - Scene poster (line 475)
  - `data["galleries"][*]["images"]` - Gallery images (line 502)
  - `data["performers"][*]["image_path"]` - Performer photos (line 469)

**Caching:**
- Plex HTTP cache: 0.1 seconds (line 19 in `__init__.py`)
- Query results cached at Plex media server level

## Authentication & Identity

**Auth Provider:**
- Custom (Stash API Key)
- Implementation:
  - Optional API key from `Prefs['APIKey']` (lines 26-27, 48-49)
  - Appended as `&apikey={key}` query parameter to GraphQL requests
  - Plex token via environment variable `PLEXTOKEN` for rating sync (line 274)

## Monitoring & Observability

**Error Tracking:**
- None detected

**Logs:**
- Plex Log framework (built-in)
- Debug logging controlled by `debug` preference (line 7-11)
- Log statements throughout `__init__.py` at key decision points
- Exception logging: `Log.Exception()` at line 490

## CI/CD & Deployment

**Hosting:**
- Plex Media Server instance (self-hosted or Plex Cloud)
- Plugin installed in Plex plugins directory

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars:**
- `PLEXTOKEN` - Plex authentication token (only when SaveUserRatings enabled, line 274)

**Optional configuration:**
- All feature flags and connection details via Plex preferences UI
- No .env files or external config files required

**Secrets location:**
- Plex UI preferences (APIKey stored in Plex plugin settings)
- PLEXTOKEN as environment variable on Plex server

## Webhooks & Callbacks

**Incoming:**
- None - This plugin is pull-based

**Outgoing:**
- Bidirectional GraphQL mutations to Stash:
  - `bulkSceneUpdate` mutation to add Plex URL to Stash scenes (line 529)
  - Updates triggered when `AddPlexURL` preference is enabled

## API Query Examples

**Stash GraphQL - Scene Search (GET):**
```
/graphql?query=query{findScenes(scene_filter:{path:{value:"\"FILENAME\"",modifier:INCLUDES}}){scenes{id,title,date,studio{id,name},performers{name}}}}&apikey=KEY
```
(lines 161-163)

**Stash GraphQL - Scene Details (GET):**
```
/graphql?query=query{findScene(id:SCENE_ID){id,title,details,urls,date,files{path},rating100,paths{screenshot,stream}movies{movie{id,name}}studio{id,name,image_path,parent_studio{id,name,details}}organized,stash_ids{stash_id,endpoint}tags{id,name}performers{name,image_path,tags{id,name}}movies{movie{name}}galleries{id,title,url}}}&apikey=KEY
```
(line 189)

**Stash GraphQL - Update URLs (POST):**
```json
{
  "query": "mutation UpdateSceneURLs($input: BulkSceneUpdateInput!){ bulkSceneUpdate(input: $input) { id, urls } }",
  "variables": {
    "input": {
      "ids": [SCENE_ID],
      "urls": {
        "values": "plex/library/metadata/MEDIA_ID",
        "mode": "ADD"
      }
    }
  },
  "operationName": "UpdateSceneURLs"
}
```
(line 529)

**Plex API - Get Rating Key (GET):**
```
/library/metadata/{media_id}?X-Plex-Token=TOKEN
```
(line 281)

**Plex API - Set User Rating (GET-as-POST):**
```
/:/rate?key=RATING_KEY&identifier=IDENTIFIER&rating=RATING&X-Plex-Token=TOKEN
```
(line 307)

---

*Integration audit: 2026-01-24*
