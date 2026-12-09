from .errors import ModuleError, ResourceLimit


def read_module(name, roots, remaining, loc):
    # Names are validated identifiers. Roots and their contents are host-controlled.
    for root in roots:
        path = root / (name + ".fs")
        try:
            if path.is_symlink():
                raise ModuleError("symlinked module file", loc)
            if not path.exists():
                continue
            if not path.is_file() or path.resolve().parent != root:
                raise ModuleError("invalid module path", loc)
            with path.open("rb") as stream:
                data = stream.read(remaining + 1)
            if len(data) > remaining:
                raise ResourceLimit("source size limit", loc)
            return data.decode("utf-8"), str(path)
        except (OSError, UnicodeError):
            raise ModuleError("unreadable module", loc) from None
    raise ModuleError("module unavailable", loc)
