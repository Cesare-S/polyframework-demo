from extract import extract


def compute(data, args):
    text, category, keywords, pages = extract(data)
    return (dict(category=category, keywords=keywords, pages=pages),
            text.encode(), 'extracted.txt', 'text/plain')
