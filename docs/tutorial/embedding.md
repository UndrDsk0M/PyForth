# Call PyForth from Python

Save the following as `classify.py` and run `python classify.py` in the environment where you installed PyForth. The native word `lookup` retrieves a record from a Python dictionary. The Forth words add its status.

```python
from pyforth import VM

records = {"a7": {"name": "İpek", "score": 12}}
vm = VM()
vm.register("lookup", records.get, inputs=1, outputs=1)
vm.load("""
: label dup "score" get 10 >= if "pass" else "retry" then ;
: classify lookup label "status" swap put ;
""", filename="classify.fs")

record, = vm.call("classify", ["a7"])
print(record["status"])
assert records["a7"] == {"name": "İpek", "score": 12}
```

The program prints `pass`. Here `load` registers definitions. The later `call` starts a fresh stack with the key and returns a list of stack values. Unpacking the list checks that this word returned exactly one item. The assertion demonstrates that updating the Forth record left the dictionary entry intact.

A missing key makes `records.get` return `None`, which enters the VM as `null`. Reading a field from it raises `TypeMismatch`. An application that expects missing records can check for null before accessing fields.
