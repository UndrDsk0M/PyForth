# Transform a record

PyForth accepts JSON object and array literals. A map key is a double-quoted string. This program reads one field and adds another.

```forth
: label dup "score" get 10 >= if "pass" else "retry" then ;
: classify dup label "status" swap put nip ;
{"name":"İpek","score":12} classify "status" get .
```

It prints `pass`. Change the score to `9` and the same program prints `retry`.

## Follow the update

`label` leaves its input record and a label on the stack. In `classify`, the first `dup` retains another copy of the original. After `"status" swap`, the top three items are the record, the field name, and the label. The word `put` consumes those three and returns an updated map. Finally, `nip` discards the retained original.

You can simplify the definition because `label` already keeps its input. The next lesson uses the shorter form.

```forth
: label dup "score" get 10 >= if "pass" else "retry" then ;
: classify label "status" swap put ;
{"name":"İpek","score":9} classify "status" get .
```

The simplified program prints `retry`.
