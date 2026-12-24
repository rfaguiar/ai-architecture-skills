import html


def page(text):
    return f"<main><p>{html.escape(str(text))}</p></main>"
