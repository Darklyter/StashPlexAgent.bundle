import os, re, json, urllib, urllib2, datetime

# Plex's own server, used only to sync user ratings (SaveUserRatings).
PLEX_HOST = 'http://127.0.0.1:32400'

SEARCH_QUERY = """
query FindScenesByPath($scene_filter: SceneFilterType!) {
  findScenes(scene_filter: $scene_filter, filter: {per_page: 50}) {
    scenes {
      id title date
      files { path }
      studio { name }
      performers { name tags { id } }
    }
  }
}"""

SCENE_QUERY = """
query FindScene($id: ID!) {
  findScene(id: $id) {
    id title details urls date organized rating100
    files { path }
    paths { screenshot }
    studio { id name parent_studio { id name } }
    stash_ids { stash_id endpoint }
    tags { id name }
    performers { name disambiguation image_path tags { id name } }
    groups { group { id name } }
    galleries { id title }
  }
}"""

GALLERY_IMAGES_QUERY = """
query GalleryImages($gallery: ID!) {
  findImages(image_filter: {galleries: {value: [$gallery], modifier: INCLUDES}}, filter: {per_page: -1}) {
    images {
      id title
      paths { image }
      visual_files {
        ... on ImageFile { width height }
        ... on VideoFile { width height }
      }
    }
  }
}"""

ADD_URL_MUTATION = """
mutation UpdateSceneURLs($input: BulkSceneUpdateInput!) {
  bulkSceneUpdate(input: $input) { id }
}"""


class StashError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def debug_enabled():
    return bool(Prefs['debug'])

def LogDebug(message):
    if debug_enabled():
        Log(message)

def to_unicode(value):
    if value is None:
        return u''
    if isinstance(value, str):
        return value.decode('utf-8', 'replace')
    return unicode(value)

def pref_text(name, default=u''):
    """A text preference as unicode, unstripped (prefixes keep their trailing space)."""
    value = Prefs[name]
    return to_unicode(value) if value else default

def pref_id_set(name):
    """A comma separated list of Stash IDs; '0' or blank means none."""
    ids = [x.strip() for x in pref_text(name).split(u',')]
    return set(x for x in ids if x and x != u'0')

def api_key():
    return pref_text('APIKey').strip()

def api_headers():
    key = api_key()
    return {'ApiKey': key} if key else {}

def with_api_key(url):
    """Plex fetches some URLs itself (performer photos), so they need the key in the URL."""
    key = api_key()
    if not key:
        return url
    return url + ('&' if '?' in url else '?') + urllib.urlencode({'apikey': key.encode('utf-8')})

def stash_base_url():
    scheme = 'https' if Prefs['UseHTTPS'] else 'http'
    host = pref_text('Hostname', u'127.0.0.1').strip()
    port = pref_text('Port').strip()
    return u'%s://%s:%s' % (scheme, host, port) if port else u'%s://%s' % (scheme, host)

def stash_graphql(query, variables=None, retry=True):
    """POST a GraphQL query to Stash and return its 'data'. Raises on HTTP or GraphQL errors."""
    url = stash_base_url() + u'/graphql'
    body = json.dumps({'query': query, 'variables': variables or {}})
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    headers.update(api_headers())
    LogDebug(u'Stash GraphQL %s variables=%s' % (url, json.dumps(variables or {})))
    try:
        response = json.loads(HTTP.Request(url, data=body, headers=headers, method='POST',
                                           cacheTime=0, immediate=True).content)
    except Exception as e:
        if retry:
            Log(u'Stash request failed (%s), retrying once' % e)
            return stash_graphql(query, variables, retry=False)
        raise
    if response.get('errors'):
        raise StashError(u'; '.join(to_unicode(err.get('message')) for err in response['errors']))
    return response.get('data') or {}

def fetch_image(url):
    return HTTP.Request(url, headers=api_headers(), cacheTime=0, immediate=True).content

def regex_escape(text):
    """Escape for Stash's (Go RE2) regex matching; re.escape would also escape non-ASCII letters."""
    return re.sub(r'([\\.+*?()|\[\]{}^$])', r'\\\1', text)

def performer_label(performer):
    """Name, plus Stash's disambiguation if enabled, so same-named performers stay apart in Plex."""
    name = to_unicode(performer.get('name')).strip()
    disambiguation = to_unicode(performer.get('disambiguation')).strip() if Prefs['UsePerformerDisambiguation'] else u''
    return u'%s (%s)' % (name, disambiguation) if name and disambiguation else name

def path_stem(path):
    """File name without folders or extension; handles both / and \\ separators."""
    name = re.split(r'[\\/]', to_unicode(path))[-1]
    return os.path.splitext(name)[0]

def run_step(name, function, *args):
    """Run one part of the update so a failure in it doesn't stop the others."""
    try:
        function(*args)
    except Exception as e:
        Log.Exception(u'Error while setting %s: %s' % (name, e))

def add_collection(metadata, name):
    if name:
        LogDebug(u'Adding collection: %s' % name)
        metadata.collections.add(name)


# ---------------------------------------------------------------- title

def remove_prefix(text, prefix):
    if prefix and text.startswith(prefix):
        return text[len(prefix):]
    return text

def title_performer(data):
    """Name of the first performer not tagged with one of the ignored tags."""
    ignore_tags = pref_id_set('IgnoreTags')
    for performer in data.get('performers') or []:
        name = to_unicode(performer.get('name')).strip()
        if not name:
            continue
        # (Plex's sandbox has no any() or all() builtins.)
        if [tag for tag in performer.get('tags') or [] if tag.get('id') in ignore_tags]:
            continue
        return name
    return u''

def FormattedTitle(data, fallback_title=None):
    """Build the Plex title from the TitleFormat preference."""
    title = to_unicode(data.get('title')).strip()
    if not title:
        Log(u'Stash title is empty, using fallback title: %s' % fallback_title)
        return fallback_title

    performer = title_performer(data)
    if performer:
        stripped = title
        if Prefs['RemovePerformerFromTitle']:
            stripped = remove_prefix(stripped, performer)
        # Keep the original if the title was nothing but the performer's name.
        title = re.sub(u'^[-\u2013\u2014:|]\\s+', u'', stripped.strip()).strip() or title

    files = data.get('files') or []
    values = {
        'performer': performer,
        'title': title,
        'date': to_unicode(data.get('date')),
        'studio': to_unicode((data.get('studio') or {}).get('name')),
        'filename': path_stem(files[0].get('path')) if files else u'',
    }
    title_format = pref_text('TitleFormat', u'{title}')
    try:
        result = title_format.format(**values)
    except (KeyError, IndexError, ValueError) as e:
        Log(u'TitleFormat "%s" is invalid (%s); using the plain title' % (title_format, e))
        return title

    # Tidy up after empty fields: "( )", "[]", and separators left dangling at either end.
    result = re.sub(r'\(\s*\)|\[\s*\]', u'', result)
    result = re.sub(r'\s+-(\s+-)+\s+', u' - ', result)
    result = re.sub(r'^[\s\-]*-\s+|\s+-[\s\-]*$', u'', result)
    result = re.sub(r'\s{2,}', u' ', result).strip()
    return result or title


# ---------------------------------------------------------------- agent

class StashPlexAgent(Agent.Movies):
    name = 'Stash Plex Agent'
    languages = [Locale.Language.English]
    primary_provider = True
    fallback_agent = False
    contributes_to = None
    persist_stored_files = False
    accepts_from = ['com.plexapp.agents.xbmcnfo', 'com.plexapp.agents.phoenixadult', 'com.plexapp.agents.data18-phoenix', 'com.plexapp.agents.adultdvdempire']

    def search(self, results, media, lang=Locale.Language.English):
        path = to_unicode(String.Unquote(media.items[0].parts[0].file))
        stem = path_stem(path)
        if not stem:
            Log(u'No file name to search for')
            return

        if Prefs['UseFullMediaPath']:
            path_filter = {'value': path, 'modifier': 'EQUALS'}
        elif u'"' in stem:
            # Stash reads double quotes in an INCLUDES value as phrase marks, so a name that
            # contains one is matched with an exact (slower) regex on the file name instead.
            path_filter = {'value': u'(^|[\\\\/])%s\\.[^.\\\\/]+$' % regex_escape(stem), 'modifier': 'MATCHES_REGEX'}
        else:
            # Quoted, so Stash matches the whole name as one phrase.
            path_filter = {'value': u'"%s"' % stem, 'modifier': 'INCLUDES'}

        try:
            scenes = stash_graphql(SEARCH_QUERY, {'scene_filter': {'path': path_filter}})['findScenes']['scenes']
        except Exception as e:
            Log.Exception(u'Stash search for "%s" failed: %s' % (path, e))
            return
        LogDebug(u'Search for "%s" found %d scene(s)' % (stem, len(scenes)))

        # INCLUDES also finds longer names ("scene1" matches "scene10"), so prefer exact file names.
        exact_ids = set(scene['id'] for scene in scenes
                        if [f for f in scene.get('files') or [] if path_stem(f.get('path')).lower() == stem.lower()])
        for scene in scenes:
            if scene['id'] in exact_ids:
                score = 100 if len(exact_ids) == 1 else 95
            elif len(scenes) == 1:
                score = 90
            else:
                score = 80

            date = to_unicode(scene.get('date'))
            title = to_unicode(scene.get('title')).strip() or stem
            fallback = u'%s - %s' % (title, date) if date else title
            name = FormattedTitle(scene, fallback) if Prefs['UseFormattedTitle'] else fallback

            Log(u'Title found: %s  Score: %d  ID: %s' % (name, score, scene['id']))
            extra = {'year': int(date[:4])} if date[:4].isdigit() else {}
            results.Append(MetadataSearchResult(id=str(scene['id']), name=name, score=score, lang=lang, **extra))

    def update(self, metadata, media, lang=Locale.Language.English, force=False):
        Log(u'update(%s)' % metadata.id)
        try:
            data = stash_graphql(SCENE_QUERY, {'id': metadata.id}).get('findScene')
        except Exception as e:
            Log.Exception(u'Could not fetch scene %s from Stash: %s' % (metadata.id, e))
            return

        if not data:
            # The Plex item still points at a Stash scene ID that no longer exists.
            # Flag it so it is easy to find and re-match by hand.
            Log(u'No scene with ID %s in Stash' % metadata.id)
            if not to_unicode(metadata.title).startswith(u'ZZZFIXME'):
                metadata.title = u'ZZZFIXME ' + to_unicode(metadata.title)
            return

        metadata.collections.clear()
        if Prefs['AddOrganizedCollectionTag'] and data.get('organized'):
            add_collection(metadata, pref_text('OrganizedCollectionTagName', u'Organized'))

        if not self.scrape_allowed(data):
            return

        run_step('date', self.set_date, metadata, data)
        run_step('title', self.set_title, metadata, data)
        run_step('studio', self.set_studio, metadata, data)
        run_step('rating', self.set_rating, metadata, media, data)
        run_step('summary', self.set_summary, metadata, data)
        run_step('collections', self.set_collections, metadata, data)
        run_step('genres', self.set_genres, metadata, data)
        run_step('performers', self.set_roles, metadata, data)
        run_step('images', self.set_images, metadata, data)
        if Prefs['AddPlexURL']:
            run_step('Plex URL in Stash', self.add_plex_url, media, data)

    # ------------------------------------------------------------ update steps

    def scrape_allowed(self, data):
        checks = [
            ('RequireOrganized', bool(data.get('organized'))),
            ('RequireURL', bool(data.get('urls'))),
            ('RequireStashID', bool(data.get('stash_ids'))),
        ]
        for pref, passed in checks:
            if not Prefs[pref]:
                continue
            if not passed:
                Log(u"Scene %s failed the '%s' check; not updating its metadata" % (data['id'], pref))
                return False
            LogDebug(u"Passed the '%s' check" % pref)
        return True

    def set_date(self, metadata, data):
        if not data.get('date'):
            return
        # Stash dates are YYYY-MM-DD (allow YYYY-MM or YYYY too). dateutil is avoided: Plex's
        # sandbox imports dateutil.parser as the parser class, not the module, unlike plain Python.
        text = data['date'].strip()[:10]
        date_format = {10: '%Y-%m-%d', 7: '%Y-%m', 4: '%Y'}.get(len(text), '%Y-%m-%d')
        date = datetime.datetime.strptime(text, date_format).date()
        metadata.originally_available_at = date
        metadata.year = date.year

    def set_title(self, metadata, data):
        title = to_unicode(data.get('title')).strip()
        if not title:
            return
        if Prefs['UseFormattedTitle']:
            title = FormattedTitle(data, title)
        metadata.title = title

    def set_studio(self, metadata, data):
        if data.get('studio'):
            metadata.studio = data['studio']['name']

    def set_rating(self, metadata, media, data):
        rating100 = data.get('rating100')
        if rating100 is None:
            return
        rating = rating100 / 10.0  # Plex rates out of 10
        metadata.rating = rating
        if Prefs['CreateRatingTags']:
            stars = int(round(rating100 / 20.0))  # Stash and Plex both show 5 stars
            if stars > 0:
                add_collection(metadata, u'Rating: %d Star%s' % (stars, u'' if stars == 1 else u's'))
        if Prefs['SaveUserRatings']:
            self.sync_user_rating(media, rating)

    def sync_user_rating(self, media, rating):
        token = os.environ.get('PLEXTOKEN')
        if not token:
            Log(u'SaveUserRatings is on, but Plex did not give the agent a PLEXTOKEN; skipping')
            return
        token_query = urllib.urlencode({'X-Plex-Token': token})
        item_url = '%s/library/metadata/%s?%s' % (PLEX_HOST, media.id, token_query)
        container = json.loads(HTTP.Request(item_url, headers={'Accept': 'application/json'},
                                            cacheTime=0, immediate=True).content)['MediaContainer']
        item = container['Metadata'][0]
        current = float(item.get('userRating') or 0)
        if abs(current - rating) < 0.01:
            LogDebug(u'Plex user rating is already %s' % rating)
            return
        rate_query = urllib.urlencode({
            'key': item.get('ratingKey') or media.id,
            'identifier': container.get('identifier') or 'com.plexapp.plugins.library',
            'rating': rating,
        })
        Log(u'Setting Plex user rating from %s to %s' % (current, rating))
        request = urllib2.Request('%s/:/rate?%s&%s' % (PLEX_HOST, rate_query, token_query))
        request.get_method = lambda: 'PUT'
        urllib2.urlopen(request, timeout=30).read()

    def set_summary(self, metadata, data):
        if data.get('details'):
            metadata.summary = data['details'].replace('\n', ' ').replace('\r', '').replace('\t', '')

    def set_collections(self, metadata, data):
        studio = data.get('studio')
        if Prefs['CreateSiteCollectionTags'] and studio:
            prefix = pref_text('PrefixSiteCollectionTags', u'Site: ') if Prefs['CustomSiteCollectionPrefix'] else u''
            add_collection(metadata, prefix + studio['name'])

        if Prefs['CreateStudioCollectionTags'] and studio:
            prefix = pref_text('PrefixStudioCollectionTags', u'Studio: ') if Prefs['CustomStudioCollectionPrefix'] else u''
            parent = studio.get('parent_studio')
            if parent:
                add_collection(metadata, prefix + parent['name'])
            elif Prefs['UseSiteForStudioCollectionTags']:
                add_collection(metadata, prefix + studio['name'])

        if Prefs['CreateMovieCollectionTags']:
            prefix = pref_text('PrefixMovieCollectionTags', u'Movie: ')
            for entry in data.get('groups') or []:
                name = (entry.get('group') or {}).get('name')
                if name:
                    add_collection(metadata, prefix + name)

        if Prefs['CreatePerformerCollectionTags']:
            prefix = pref_text('PrefixPerformerCollectionTags', u'Actor: ')
            for performer in data.get('performers') or []:
                if performer.get('name'):
                    add_collection(metadata, prefix + performer_label(performer))

    def set_genres(self, metadata, data):
        metadata.genres.clear()
        metadata.content_rating = 'XXX'  # everything from Stash is assumed to be adult
        ignore_tags = pref_id_set('IgnoreTags')
        collection_tags = pref_id_set('CreateTagCollectionTags')
        all_tags = bool(Prefs['CreateAllTagCollectionTags'])

        tags = list(data.get('tags') or [])
        if Prefs['AppendPerformerTags']:
            for performer in data.get('performers') or []:
                tags.extend(performer.get('tags') or [])

        added = set()
        for tag in tags:
            name = tag.get('name')
            if not name or name in added or tag.get('id') in ignore_tags or 'ambiguous' in name.lower():
                continue
            added.add(name)
            metadata.genres.add(name)
            # CreateTagCollectionTags lists the tags to include, or with CreateAllTagCollectionTags the tags to exclude.
            if (tag.get('id') in collection_tags) != all_tags:
                add_collection(metadata, name)

    def set_roles(self, metadata, data):
        metadata.roles.clear()
        for performer in data.get('performers') or []:
            if not performer.get('name'):
                continue
            role = metadata.roles.new()
            role.name = performer_label(performer)
            if performer.get('image_path'):
                role.photo = with_api_key(performer['image_path'])

    def set_images(self, metadata, data):
        # Images are keyed by their Stash URL, which carries a ?t= timestamp that changes when the
        # image does: an image already stored under its key is not downloaded again, and keys that
        # are no longer current are removed at the end.
        valid = {'posters': [], 'art': []}
        complete = [True]

        def add(kind, url, sort_order):
            valid[kind].append(url)
            images = getattr(metadata, kind)
            if url in images:
                return
            try:
                images[url] = Proxy.Media(fetch_image(url), sort_order=sort_order)
                LogDebug(u'Added %s image %s' % (kind, url))
            except Exception as e:
                complete[0] = False
                Log(u'Could not download %s: %s' % (url, e))

        screenshot = (data.get('paths') or {}).get('screenshot')
        if screenshot:
            # The screenshot is not used as background art: a duplicate of the poster isn't useful there.
            add('posters', screenshot, 1)

        if Prefs['IncludeGalleryImages']:
            order = 2
            for gallery in data.get('galleries') or []:
                try:
                    images = stash_graphql(GALLERY_IMAGES_QUERY, {'gallery': gallery['id']})['findImages']['images']
                except Exception as e:
                    complete[0] = False
                    Log(u'Could not list images of gallery %s: %s' % (gallery['id'], e))
                    continue
                for image in images:
                    url = (image.get('paths') or {}).get('image')
                    if not url:
                        continue
                    kinds = ['posters', 'art']
                    if Prefs['SortGalleryImages']:
                        sizes = [f for f in image.get('visual_files') or [] if f.get('width') and f.get('height')]
                        if sizes:
                            kinds = ['posters'] if sizes[0]['height'] > sizes[0]['width'] else ['art']
                    for kind in kinds:
                        add(kind, url, order)
                    order += 1

        # Only prune when everything was fetched, so a Stash outage doesn't wipe existing images.
        if complete[0]:
            metadata.posters.validate_keys(valid['posters'])
            metadata.art.validate_keys(valid['art'])

    def add_plex_url(self, media, data):
        plex_url = u'plex/library/metadata/%s' % media.id
        if plex_url in (data.get('urls') or []):
            LogDebug(u'Plex URL already exists on the Stash scene')
            return
        Log(u'Adding Plex URL %s to Stash scene %s' % (plex_url, data['id']))
        stash_graphql(ADD_URL_MUTATION, {'input': {'ids': [data['id']], 'urls': {'values': [plex_url], 'mode': 'ADD'}}})


def ValidatePrefs():
    pass

def Start():
    Log(u'Stash metadata agent started; debug logging is %s' % ('on' if debug_enabled() else 'off'))
    HTTP.Headers['Accept'] = 'application/json'
    HTTP.CacheTime = 0.1
