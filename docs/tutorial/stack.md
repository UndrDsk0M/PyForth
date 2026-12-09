# Read the stack

The rightmost item is the top. In the terminal, `stack` shows all the items and leaves them available for the next word.

```forth
3 4 stack
swap stack
- .
```

Expected output:

```text
[3, 4]
[4, 3]
1
```

## Read a stack effect

The notation `( a b -- b a )` describes `swap`. The left side shows the inputs in stack order, and the right side shows what remains. Stack effects describe words in this guide. Type only the program itself into a source file.

| After this token | Stack | What happened |
| --- | --- | --- |
| `3` | `[3]` | Push 3 |
| `4` | `[3, 4]` | Push 4 |
| `swap` | `[4, 3]` | Exchange the top two items |
| `-` | `[1]` | Subtract 3 from 4 |
| `.` | `[]` | Print and remove 1 |

Try removing `swap` and running the file again. The last line becomes `-1`. Operand order also matters for division, comparisons, and map lookups.
