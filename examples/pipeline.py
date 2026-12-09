"""Run after installing PyForth in a virtual environment."""
from pyforth import VM


def main():
    vm = VM()
    catalog = {"welcome": {"title": "سلام İstanbul", "tags": ["English"]}}
    vm.register("lookup", catalog.get, inputs=1, outputs=1)
    vm.load(': enrich "id" get lookup "status" "ready" put ;')
    rows = vm.call("enrich", [{"id": "welcome"}])
    if len(rows) != 1:
        raise ValueError("pipeline must return one record")
    print(rows[0])


if __name__ == "__main__":
    main()
