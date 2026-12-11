import base64
from html import escape
from itertools import groupby


def svg_image(body):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 220" '
           'font-family="system-ui, sans-serif" font-size="12" fill="#62726a">'
           + body + '</svg>')
    return base64.b64encode(svg.encode()).decode("ascii")


def label(x, y, value, anchor="start"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(str(value))}</text>'


def make_charts(stats):
    if stats is None:
        return []

    grid = "".join(f'<path d="M66 {y}H518" stroke="#e4ebe5"/>' for y in (22, 62, 102, 142, 182))
    line = []
    for present, group in groupby(stats["series"], key=lambda point: point is not None):
        if not present:
            continue
        points = [(66 + x * 452, 182 - y * 160) for x, y in group]
        coordinates = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        line.append(f'<polyline points="{coordinates}" fill="none" stroke="#267658" '
                    'stroke-linecap="round" stroke-linejoin="round" stroke-width="3"/>')
        if len(points) == 1 or len(stats["series"]) <= 20:
            line.extend(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="#267658"/>' for x, y in points)
    line_labels = label(57, 26, stats["max"], "end") + label(57, 186, stats["min"], "end")
    line_labels += label(66, 207, "First row") + label(518, 207, "Last row", "end")

    distribution = stats["distribution"]
    largest = max(item["count"] for item in distribution)
    width = 452 / len(distribution)
    bars = []
    for index, item in enumerate(distribution):
        center = 66 + (index + 0.5) * width
        height = 145 * item["count"] / largest
        bar_width = min(90, width * 0.65)
        bars.append(f'<rect x="{center - bar_width / 2:.2f}" y="{182 - height:.2f}" '
                    f'width="{bar_width:.2f}" height="{height:.2f}" rx="4" fill="#579f80"/>')
        bars.append(label(round(center), round(174 - height), item["count"], "middle"))
        if index % 2 == 0:
            bars.append(label(round(center), 207, item["label"], "middle"))
    return [svg_image(grid + line_labels + "".join(line)),
            svg_image(grid + "".join(bars))]
