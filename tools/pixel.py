"""Small self-contained pixel alphabet for the SVG profile."""
from xml.etree import ElementTree
import re

# Five columns per glyph, top pixel in the least significant bit.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", """
7e0909097e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901
3e41495172 7f0808087f 41417f4141 2040413f01 7f08142241 7f40404040
7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946
2649494932 01017f0101 3f4040403f 1f2040201f 7f2018207f 6314081463
0304780403 6151494543
3e5149453e 00427f4000 6251494946 2241494936 1814127f10
2745454539 3e49494932 0171090503 3649494936 264949493e
""".split()))
FONT.update({' ': '000000', '/': '6010080403', '.': '6060', ',': 'a060',
             '+': '08083e0808', '@': '3e415d551e', '–': '08080808',
             '-': '08080808', '→': '08082a1c08'})


def pixel_label(match):
    source = match.group()
    node = ElementTree.fromstring(source)
    size = int(node.get('font-size'))
    step = 8 if size == 64 else 2 if size >= 15 else 1.65
    cursor, pixels = 0, []
    stops = [(0, 0)]
    for letter in node.text.upper():
        for column in bytes.fromhex(FONT[letter]):
            for y in range(7):
                if column & (1 << y):
                    pixels.append(f'M{cursor} {y}h1v1h-1Z')
            cursor += 1
        cursor += 1
        stops.append((cursor, len(pixels)))
    anchor = node.get('text-anchor', 'start')
    x = float(node.get('x')) - (cursor - 1) * step * {'start': 0, 'middle': .5, 'end': 1}[anchor]
    y = float(node.get('y')) - 7 * step
    # Keep the original text for selection and accessible names.
    hidden = source.replace('<text ', '<text opacity="0" ')
    attrs = (f'shape-rendering="geometricPrecision" aria-hidden="true" fill="{node.get("fill")}" '
             f'transform="translate({x} {y}) scale({step})"')
    if node.get('data-typing') != 'true':
        return hidden + f'<path {attrs} d="{"".join(pixels)}"/>'

    # Spaces and punctuation have different widths. Track each glyph boundary.
    count = len(stops) - 1
    frames = ''.join(f'{100*i/count:.5f}%{{transform:translateX({pos}px)}}'
                     for i, (pos, _) in enumerate(stops))
    letters = ''.join(
        f'<path style="animation:reveal 70ms steps(1) {i*70}ms both" d="{"".join(pixels[a:b])}"/>'
        for i, ((_, a), (_, b)) in enumerate(zip(stops, stops[1:])) if a != b)
    return (hidden + f'<style>@keyframes typing{{{frames}}}'
            '@keyframes reveal{from{opacity:0}to{opacity:1}}'
            '@keyframes blink{50%{opacity:0}}</style>'
            f'<g {attrs}>{letters}<rect width="1" height="7" '
            f'style="animation:typing {count*70}ms steps(1) forwards,blink 1s steps(1) infinite"/></g>')


def pixel_labels(svg):
    return re.sub(r'<text [^>]+>[^<]*</text>', pixel_label, svg)
