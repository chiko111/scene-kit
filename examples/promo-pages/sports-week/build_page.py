"""Builds sports-week.page.json (scene-kit Page v1) from the generated artwork (manifest.json sizes).
Run: python3 -I build_page.py
Layout mirrors the converted inbet path page (build.py → inbet_scene): a tall path of cards with chevrons
between them, header on top, podium at the bottom; desktop 1920 wide + mobile 750 wide.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'sports-week.page.json')
CDN = 'https://ibbgcdn.kubdev.com/common-content/landing-pages/container/sports-week/'
SIZES = {a['name']: (a['width'], a['height']) for a in json.load(open(os.path.join(HERE, 'manifest.json'), encoding='utf-8'))}


def r2(v):
    return round(v, 2)


def hover(px_per_u):
    # same as the inbet cards: scale 1.07, lift 8px, brightness 1.15, cyan glow 20px
    return {'scale': 1.07, 'lift': r2(8 / px_per_u), 'brightness': 1.15,
            'glow': {'color': 'accent', 'blur': r2(20 / px_per_u), 'opacity': 0.8}, 'durationMs': 500}


def img(id_, name, file, x, y, w, aspect, effects=(), alt='', action=None, hov=None, fit='contain'):
    iw, ih = SIZES[file]
    h = w * aspect / (iw / ih)  # frame height in % of scene height keeping the picture's ratio
    n = {'id': id_, 'name': name, 'type': 'image', 'uri': CDN + file + '.webp', 'fit': fit, 'alt': alt, 'radius': 0,
         'frame': {'x': r2(x), 'y': r2(y), 'w': r2(w), 'h': r2(h), 'rotation': 0},
         'opacity': 1, 'hidden': False, 'shadow': None, 'effects': list(effects)}
    if action:
        n['action'] = action
    if hov:
        n['hover'] = hov
    return n, h


def nav(route, path, params=None):
    a = {'type': 'navigate', 'route': route, 'webPath': path}
    if params:
        a['params'] = params
    return a


CARDS = [
    ('card1-boosted-odds', 'left', 'Boosted odds on top matches', nav('Sport', '/sport/boosted-odds'), 'slideRight'),
    ('card2-free-bet', 'right', '€10 free bet for new customers', nav('Promo', '/promotions/free-bet', {'slug': 'free-bet'}), 'slideLeft'),
    ('card3-accumulator', 'left', 'Accumulator bonus up to +50% on combo bets', nav('Sport', '/sport/accumulator'), 'zoomIn'),
    ('card4-cashback', 'right', 'Up to 20% cashback on losing bets', nav('Promo', '/promotions/cashback', {'slug': 'cashback'}), 'slideLeft'),
    ('card5-champions-league', 'left', 'Champions League – special markets', nav('Sport', '/sport/champions-league'), 'bounceIn'),
    ('card6-live-bonus', 'right', 'Live bonus every evening', nav('Sport', '/sport/live'), 'slideLeft'),
]


def scene(mobile):
    aspect = 750 / 3400 if mobile else 1920 / 4400  # matches bg-mob / bg-desk
    px_per_u = 3.9 if mobile else 14.4              # same conversion as the inbet page
    nodes = []
    bg, _ = img('bg', 'Background', 'bg-mob' if mobile else 'bg-desk', 0, 0, 100, aspect, fit='cover')
    bg['frame']['h'] = 100
    nodes.append(bg)

    hw = 92 if mobile else 68
    header, hh = img('header', 'SPORTS WEEK', 'header-mob' if mobile else 'header-desk', 50 - hw / 2,
                     2.2 if mobile else 3.0, hw, aspect,
                     effects=[{'type': 'enter', 'preset': 'fadeDown', 'delayMs': 0, 'durationMs': 900}],
                     alt='Sports Week – offers every day', hov=hover(px_per_u))
    nodes.append(header)

    y = (2.2 if mobile else 3.0) + hh + (2.0 if mobile else 2.2)

    def card_w(iw):
        return min(94, 66 + iw / 1430 * 28) if mobile else iw / 1920 * 100 * 0.7

    # podium first, so the chevron gaps can stretch the path down to it (no empty band)
    pw = 92 if mobile else 52
    p_iw, p_ih = SIZES['podium']
    ph = pw * aspect / (p_iw / p_ih)
    p_top = 100 - ph - 1.0
    cards_h = sum(card_w(SIZES[f][0]) * aspect / (SIZES[f][0] / SIZES[f][1]) for f, *_ in CARDS)
    gap = max(3.0, min(9.0, (p_top - 1.5 - y - cards_h) / (len(CARDS) - 1)))
    chev_w = 13 if mobile else 6
    for i, (file, side, alt, action, preset) in enumerate(CARDS):
        iw, _ = SIZES[file]
        # desktop: widths follow the artwork (1030–1430 px of a 1920 canvas); mobile: 86–96%
        w = card_w(iw)
        shift = (3 if mobile else 8) * (-1 if side == 'left' else 1)
        x = max(1, min(99 - w, 50 - w / 2 + shift))
        loop = ({'type': 'float', 'distance': r2((10 if i % 2 == 0 else 8) / px_per_u), 'durationMs': 2500 + 250 * (i % 3),
                 'delayMs': 300 + i * 350}
                if i not in (2, 4) else
                {'type': 'wiggle', 'angle': 1.2, 'durationMs': 1600, 'delayMs': 300 + i * 350})
        card, ch = img(f'card{i + 1}', f'Card {i + 1} – {file.split("-", 1)[1]}', file, x, y, w, aspect,
                       effects=[{'type': 'enter', 'preset': preset, 'delayMs': 120 + i * 140, 'durationMs': 900}, loop],
                       alt=alt, action=action, hov=hover(px_per_u))
        nodes.append(card)
        y += ch
        if i < len(CARDS) - 1:
            nxt = CARDS[i + 1][1]
            cfile = 'chevron-down-left' if (side == 'right' and nxt == 'left') else 'chevron-down-right' if (side == 'left' and nxt == 'right') else 'chevron-down'
            chev, chh = img(f'chev{i + 1}', f'Chevron {i + 1}', cfile, 50 - chev_w / 2, y + (gap - 0) / 2 - chev_w * aspect / 2 + 0.2,
                            chev_w, aspect,
                            effects=[{'type': 'enter', 'preset': 'fade', 'delayMs': 300 + i * 140, 'durationMs': 700},
                                     {'type': 'float', 'distance': r2(6 / px_per_u), 'durationMs': 1400, 'delayMs': i * 200},
                                     {'type': 'parallax', 'depth': 0.2}])
            nodes.append(chev)
            y += gap

    py = max(y + 1.5, p_top)
    pod, _ = img('podium', 'Podium', 'podium', 50 - pw / 2, py, pw, aspect, alt='Football on a podium',
                 effects=[{'type': 'timeline', 'delayMs': 600, 'repeat': 'none', 'keyframes': [
                     {'atMs': 0, 'opacity': 0, 'x': 0, 'y': 3, 'scale': 0.8, 'rotate': 0, 'easing': 'linear'},
                     {'atMs': 650, 'opacity': 1, 'x': 0, 'y': -0.5, 'scale': 1.05, 'rotate': 0, 'easing': 'easeOut'},
                     {'atMs': 1000, 'opacity': 1, 'x': 0, 'y': 0, 'scale': 1, 'rotate': 0, 'easing': 'back'}]}])
    nodes.append(pod)
    end = py + ph
    if end > 99.5:
        raise SystemExit(f'{"mobile" if mobile else "desktop"} layout overflows: ends at {end:.1f}%')
    return {'version': 1, 'id': f'sports_week_{"m" if mobile else "d"}',
            'name': f'Sports Week – {"mobile" if mobile else "desktop"}', 'aspectRatio': round(aspect, 6),
            'background': 'background', 'nodes': nodes}, end


def b(text, bold=False):
    return {'text': text, 'bold': bold}


TERMS = [
    ('numbered', [b('The “'), b('SPORTS WEEK', True), b('” campaign runs from 01.12.2026 00:00 to 07.12.2026 23:59.')]),
    ('numbered', [b('Only registered and verified inbet.com users aged '), b('18 or over', True), b(' may take part in the campaign.')]),
    ('numbered', [b('Each campaign offer can be used once per user, unless stated otherwise.')]),
    ('numbered', [b('Boosted odds apply only to selected events marked in the “Sports” section.')]),
    ('numbered', [b('The '), b('€10', True), b(' free bet is credited to new customers after a first deposit of at least €10.')]),
    ('numbered', [b('The accumulator bonus applies to combo bets with at least 3 selections at odds of 1.30 or higher.')]),
    ('numbered', [b('The maximum accumulator bonus is '), b('€500', True), b(' per bet.')]),
    ('numbered', [b('Cashback is calculated on the net loss from single bets during the period and is paid within 48 hours after the campaign ends.')]),
    ('numbered', [b('Bonus funds are subject to a wagering requirement of '), b('x5', True), b(' at minimum odds of 1.50 within 7 days.')]),
    ('numbered', [b('The live bonus is valid for live bets placed between 18:00 and 23:59.')]),
    ('numbered', [b('The organiser reserves the right to change or end the campaign at any time.')]),
    ('paragraph', [b('18+ | Bet responsibly. Gambling can be addictive.', True)]),
]


def page():
    desk, dend = scene(False)
    mob, mend = scene(True)
    terms = {'type': 'terms', 'title': 'TERMS AND CONDITIONS:', 'expandLabel': 'SHOW FULL TERMS AND CONDITIONS',
             'collapseLabel': 'HIDE TERMS AND CONDITIONS', 'previewBlocks': 3,
             'blocks': [{'kind': k, 'spans': s} for k, s in TERMS],
             'colors': {'background': 'background', 'card': 'surface', 'text': 'onSurface', 'accent': 'primary'},
             'font': 'heading'}
    print(f'desktop layout ends at {dend:.1f}%, mobile at {mend:.1f}%')
    return {'version': 1, 'id': 'sports-week', 'name': 'Sports Week – inbet', 'background': 'background',
            'mobileBreakpoint': 600, 'maxWidth': 1920,
            'sections': [
                {'kind': 'scene', 'id': 'path', 'scene': desk, 'mobileScene': mob},
                {'kind': 'widget', 'id': 'terms', 'widget': terms},
            ]}


if __name__ == '__main__':
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(page(), f, ensure_ascii=False, indent=2)
    print('wrote', os.path.relpath(OUT, HERE))
