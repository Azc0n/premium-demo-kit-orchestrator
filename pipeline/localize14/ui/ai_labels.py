"""One-word style names for the six fixed AI Editor slots.

Use after fix_ai_compose_profile. Only the two descriptive captions whose
adjectives overrun the art are shortened. Native tone IDs, reply bindings,
style order and the selected style remain unchanged.
"""

_NAMES = {
    'be': {'tribal': 'Племя', 'biblical': 'Біблія'},
    'id': {'biblical': 'Alkitab'},
    'kk': {'tribal': 'Тайпа', 'biblical': 'Библия'},
    'pl': {'tribal': 'Plemię'},
    'ru': {'tribal': 'Племя', 'biblical': 'Библия'},
    'uk': {'tribal': 'Плем’я', 'biblical': 'Біблія'},
}


def short_labels(profile, code):
    titles = _NAMES.get(code)
    if titles is None:
        return
    styles = profile['aiEditor']['aiStyles']
    if tuple(style['tone'] for style in styles) != ('formal', 'short', 'tribal', 'zen', 'biblical', 'corp'):
        raise ValueError('Unexpected AI style row')
    for style in styles:
        name = titles.get(style['tone'])
        if name:
            style['title'] = name
