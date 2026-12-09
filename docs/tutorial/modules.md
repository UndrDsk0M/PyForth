# Share a module

Move the reusable words into a directory you control. Create `modules/grading.fs` with the following contents.

```forth
local : label dup "score" get 10 >= if "pass" else "retry" then ;
: classify label "status" swap put ;
```

The `local` declaration makes `label` private. Other sources can call the public word `grading.classify`. Save this as `report.fs` beside the `modules/` directory.

```forth
import grading
{"name":"İpek","score":12} grading.classify "status" get .
```

Run the program from the directory containing `report.fs`.

```bash
python -m pyforth --module-root modules report.fs
```

The output is `pass`. Without the configured root, the import fails. In Python, use `VM(module_roots=["modules"])` and put `import grading` in the source you load. The VM caches a module after a successful load, so create a fresh VM when testing changes to its file.
