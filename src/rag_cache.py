from functools import lru_cache


def build_index(document, tokenize):
    return tuple(
        (
            line_no,
            raw_line,
            frozenset(tokenize(raw_line.rstrip("\r\n"))),
        )
        for line_no, raw_line in enumerate(
            document.splitlines(keepends=True),
            start=1,
        )
    )


@lru_cache(maxsize=64)
def load_index(path, document, tokenize):
    return build_index(document, tokenize)


def indexed_lines(path, tokenize):
    document = path.read_text(encoding="utf-8")
    return load_index(path, document, tokenize)


def clear_index_cache():
    load_index.cache_clear()


def index_cache_info():
    return load_index.cache_info()
