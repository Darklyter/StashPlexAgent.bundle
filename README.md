# StashPlexAgent.bundle
A very simplistic (and very much a work in progress) Plex agent to pull metadata from Stash.

Scenes are matched based on filename (without path or extension), so files must be scanned into Stash with their current filename.  A scene whose file name matches exactly is preferred over scenes whose names merely contain it.  If Plex and Stash see the same folder paths, the "UseFullMediaPath" preference matches on the whole path instead.

Requires Stash v0.27 or newer (it reads scene Groups, which replaced Movies in v0.27).

Preferences are set under the plugin, or in the library definition (if you set it as the primary agent for the library).  I'm using "Video Files Scanner" with it.

By default it will create Plex "Site: <STUDIO>" and "Studio: <STUDIO PARENT>" collection tags, but this can be disabled in preferences.  (If the studio doesn't have a parent, no Studio tag is made unless "UseSiteForStudioCollectionTags" is on, in which case the studio itself is used.)

Also Stash "Tags" are placed into Plex "Genres"

You can also set Stash tag ID numbers to ignore on import (comma separated).  Ignored tags are not added as Genres, and a performer with an ignored tag is skipped when building a formatted title.

If Stash has authentication enabled, set the API key in the preferences.  The agent sends it to Stash in a request header, but performer photo URLs are fetched by Plex itself, so for those the key is part of the URL Plex stores.

For installing just download the bundle and put it into your "\PlexMediaServer\Plex Media Server\Plug-ins" folder.  (The entire bundle as a directory...  "\StashPlexAgent.bundle")

I guarantee there will be problems.  When they pop up feel free to get with me on either the TPDB or Stash Discord channels.

Also this agent only handles scenes currently.  I haven't played with movies in Stash yet, but can take a look if there is interest.  Currently the Plex ADE agent handles that for me.

## Optional PlexSync Plugin
To further improve your Stash+Plex experience, you can install the optional "PlexSync" plugin in Stash.  This plugin automatically refreshes Plex's metadata for any scenes that are updated in Stash, so you don't ever need to run the resource-intensive "refresh all metadata" task in Plex.

See the [CommunityScripts/PlexSync](https://github.com/stashapp/CommunityScripts/blob/main/plugins/PlexSync/README.md) readme for the optional plugin's installation instructions.
