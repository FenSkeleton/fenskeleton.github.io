"""Edit the tiled home without modifying classic menu paths or widget settings."""
import xbmc
import xbmcgui

TILES = {
    'movies': ('Movies', 'Movie widgets and discovery'),
    'tv': ('TV Shows', 'Series widgets and discovery'),
    'next': ('Next Up', 'Continue your shows'),
    'random': ('Random Next Up', 'Pick a random next episode'),
    'spark': ('Because You Watched', 'Explore related titles'),
    'bookmark': ('My Lists', 'Browse your saved lists'),
    'search': ('Search', 'Find movies and shows'),
    'compass': ('Discover', 'Explore the catalogue'),
}


def layout():
    saved = xbmc.getInfoLabel('Skin.String(SkeletonOrder)').split('|')
    order = []
    hidden = set()
    for item in saved:
        key = item.lstrip('-')
        if key in TILES and key not in order:
            order.append(key)
            if item.startswith('-'):
                hidden.add(key)
    order.extend(key for key in TILES if key not in order)
    return order, hidden


def save(order, hidden):
    # Store the complete order, including hidden entries, and compact the grid.
    value = '|'.join(('-' if key in hidden else '') + key for key in order)
    xbmc.executebuiltin('Skin.SetString(SkeletonOrder,%s)' % value)
    visible = [key for key in order if key not in hidden]
    for slot in range(8):
        key = visible[slot] if slot < len(visible) else 'hidden'
        title, description = TILES.get(key, ('Hidden', 'Hidden'))
        prefix = 'SkeletonSlot%d' % (9701 + slot)
        for field, text in [('Icon', key), ('Title', title), ('Hint', description)]:
            if field == 'Hint' and slot >= 2:
                continue
            xbmc.executebuiltin('Skin.SetString(%s%s,%s)' % (prefix, field, text))


def edit():
    order, hidden = layout()
    dialog = xbmcgui.Dialog()
    index = 0
    while True:
        labels = [TILES[key][0] + ('  (hidden)' if key in hidden else '') for key in order]
        index = dialog.select('Tiled home - visibility and order', labels + ['Save layout', 'Restore default layout'], preselect=index)
        if index < 0:
            return
        if index == len(order):
            save(order, hidden)
            return
        if index == len(order) + 1:
            order, hidden, index = list(TILES), set(), 0
            continue
        key = order[index]
        action = dialog.select(TILES[key][0], ['Show' if key in hidden else 'Hide', 'Move up', 'Move down'])
        if action == 0:
            hidden.symmetric_difference_update([key])
        elif action in (1, 2):
            target = (index + (-1 if action == 1 else 1)) % len(order)
            order.insert(target, order.pop(index))
            index = target


if __name__ == '__main__':
    edit()
