import re

_V_PREFIX = re.compile(r"[vV]\.?(?=\d)")
_NUMBERS = re.compile(r"\d+(?:[._-]\d+)*")
_SEPARATOR = re.compile(r"[._-]")


def release_version(tag: str, repo_name: str = "") -> str:
    # Strip own repo name + separator, then v/v. before a digit; numeric-only tags get dots (1_36_1 -> 1.36.1).
    version = str(tag)
    name = repo_name.split("@@")[-1]
    if (name and len(version) > len(name) + 1
            and version[:len(name)].lower() == name.lower()
            and version[len(name)] in "._-"):
        version = version[len(name) + 1:]
    prefix = _V_PREFIX.match(version)
    if prefix:
        version = version[prefix.end():]
    if _NUMBERS.fullmatch(version):
        version = _SEPARATOR.sub(".", version)
    return version
