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


def pixel_label(match, index, start, final):
    source = match.group()
    node = ElementTree.fromstring(source)
    size = int(node.get('font-size'))
    step = 8 if size == 64 else 2 if size >= 15 else 1.65
    cursor, pixels = 0, []
    stops = [0]
    for letter in node.text.upper():
        for column in bytes.fromhex(FONT[letter]):
            for y in range(7):
                if column & (1 << y):
                    pixels.append(f'M{cursor} {y}h1v1h-1Z')
            cursor += 1
        cursor += 1
        stops.append(cursor)
    anchor = node.get('text-anchor', 'start')
    x = float(node.get('x')) - (cursor - 1) * step * {'start': 0, 'middle': .5, 'end': 1}[anchor]
    y = float(node.get('y')) - 7 * step
    # Keep the original text for selection and accessible names.
    hidden = source.replace('<text ', '<text opacity="0" ')
    attrs = (f'shape-rendering="geometricPrecision" aria-hidden="true" fill="{node.get("fill")}" '
             f'transform="translate({x} {y}) scale({step})"')
    # Reveal one continuous path. The clip and caret share exact glyph boundaries.
    duration = (len(stops) - 1) * 24
    timing = (f'begin="{start}ms" dur="{duration}ms" calcMode="discrete" '
              f'values="{";".join(map(str, stops[:-1]))}"')
    visibility = ('<set attributeName="visibility" to="visible" '
                  f'begin="{start}ms" dur="{"indefinite" if final else str(duration)+"ms"}"/>')
    return (hidden + f'<g {attrs}>'
            f'<clipPath id="line{index}"><rect width="{cursor}" height="7">'
            f'<animate attributeName="width" {timing}/>'
            f'<set attributeName="width" to="0" begin="0s" dur="{start}ms"/>'
            '</rect></clipPath>'
            f'<path clip-path="url(#line{index})" d="{"".join(pixels)}"/>'
            f'<rect x="{cursor}" width="1" height="7" visibility="hidden">'
            f'{visibility}<animate attributeName="x" {timing}/>'
            '<animate attributeName="opacity" values="1;0" calcMode="discrete" '
            'dur="1s" repeatCount="indefinite"/></rect></g>')


def pixel_labels(svg):
    pattern = re.compile(r'<text [^>]+>[^<]*</text>')
    # Sort by visual row, including the slightly offset activity counter.
    def order(match):
        node = ElementTree.fromstring(match.group())
        y = float(node.get('y'))
        return (507 if y == 504 else y, float(node.get('x')))

    labels = sorted(pattern.finditer(svg), key=order)
    replacements = {}
    start = 80
    for index, match in enumerate(labels):
        replacements[match.start()] = pixel_label(match, index, start, index == len(labels)-1)
        start += len(ElementTree.fromstring(match.group()).text) * 24
    return pattern.sub(lambda match: replacements[match.start()], svg)
