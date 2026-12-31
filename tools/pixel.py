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
    for letter in node.text.upper():
        for column in bytes.fromhex(FONT[letter]):
            for y in range(7):
                if column & (1 << y):
                    pixels.append(f'M{cursor} {y}h1v1h-1Z')
            cursor += 1
        cursor += 1
    anchor = node.get('text-anchor', 'start')
    x = float(node.get('x')) - (cursor - 1) * step * {'start': 0, 'middle': .5, 'end': 1}[anchor]
    y = float(node.get('y')) - 7 * step
    # Keep the original text for selection and accessible names.
    return (source.replace('<text ', '<text opacity="0" ') +
            f'<path shape-rendering="geometricPrecision" aria-hidden="true" fill="{node.get("fill")}" '
            f'transform="translate({x} {y}) scale({step})" d="{"".join(pixels)}"/>')


def pixel_labels(svg):
    return re.sub(r'<text [^>]+>[^<]*</text>', pixel_label, svg)
