import re


def clean_search(term: str) -> str:
    """Make a search term safe to put inside a PostgREST filter string.

    In that string the characters , ( ) . * have meaning. Keeping only letters,
    digits, spaces, @, - and _ means the term can never alter the filter itself.
    """
    return re.sub(r"[^\w@\- ]", "", term, flags=re.UNICODE).strip()
