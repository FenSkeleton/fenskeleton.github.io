"""Seed FenMage folders once. Kodi owns subsequent per-folder view choices."""
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys

from modules import kodi_utils as k

LIST = '50'
CATEGORIES = ('view.main', 'view.movies', 'view.tvshows', 'view.seasons',
              'view.episodes', 'view.episodes_single', 'view.premium')


def saved_view(folder):
    # Read only. Never edit Kodi's profile, including when resetting categories.
    root = Path(k.translate_path('special://database/'))
    versions = [(int(p.stem[9:]), p) for p in root.glob('ViewModes*.db')
                if p.stem[9:].isdigit()]
    if not versions:
        return False
    uri = max(versions)[1].as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True, timeout=0.05)) as db:
        return bool(db.execute('SELECT 1 FROM view WHERE window=? AND skin=? AND path=?',
                               (10025, 'skin.fenmage', folder)).fetchone())


def preferences():
    from caches.base_cache import connect_database
    db = connect_database('settings_db')
    db.execute('CREATE TABLE IF NOT EXISTS fenmage_views '
               '(category TEXT, folder TEXT, PRIMARY KEY(category, folder))')
    return db


def changed(category):
    # An explicit category change supersedes older folder choices once.
    with closing(preferences()) as db:
        db.execute('DELETE FROM fenmage_views WHERE category=?', (category,))
        db.execute('INSERT INTO fenmage_views VALUES (?, ?)', (category, ''))


def initialize(category, content, view):
    if k.get_window_id() != 10025 or category not in CATEGORIES or not view.isdigit() or len(sys.argv) < 3:
        return
    folder = sys.argv[0] + sys.argv[2]
    if not folder.startswith('plugin://plugin.video.fenskeleton/'):
        return

    def active():
        return (k.get_window_id() == 10025 and k.folder_path() == folder
                and k.container_content() == content)

    # endOfDirectory can return before Kodi has switched containers.
    for _ in range(40):
        if active():
            break
        k.sleep(25)
    else:
        return
    key = sha256(folder.encode()).hexdigest()
    with closing(preferences()) as db:
        markers = {r[0] for r in db.execute(
            'SELECT folder FROM fenmage_views WHERE category=? AND folder IN (?, ?)',
            (category, '', key))}
        if key in markers:
            return
        if '' not in markers and saved_view(folder):
            return
        if not active():
            return
        visible = 'Control.IsVisible(%s)' % view
        if not k.xbmc.getCondVisibility(visible):
            k.execute_builtin('Container.SetViewMode(%s)' % view)
            for _ in range(20):
                k.sleep(25)
                if not active():
                    return
                if k.xbmc.getCondVisibility(visible):
                    break
            else:
                return
        db.execute('INSERT OR IGNORE INTO fenmage_views VALUES (?, ?)', (category, key))
