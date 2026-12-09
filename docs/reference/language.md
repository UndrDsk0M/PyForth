# Language and word reference

Read each stack effect from left to right. The top is on the right. Each word consumes its listed inputs and leaves the outputs after `--`. Lower items remain on the stack unless a word operates on the whole stack.

## Values and source

| Form | Meaning |
| --- | --- |
| `-12`, `+4`, `2.5`, `1e3` | Decimal integers and finite floats |
| `true`, `false`, `null` | Flags 1 and 0, and a null value |
| `"İstanbul\nسلام"` | Unicode text with JSON string escapes |
| `[1,"a"]`, `{"id":1}` | Lists and maps with unique string keys |

Separate tokens with whitespace. A backslash at a token boundary starts a comment that ends at the newline. Word names are case-folded. Strings and map keys retain case. Zero, null, empty strings, empty lists, and empty maps are false in conditions.

## Arithmetic and comparisons

| Word | Stack effect | Operation |
| --- | --- | --- |
| `+` `-` `*` | `( a b -- n )` | Add, subtract, multiply |
| `/` `//` `mod` | `( a b -- n )` | True division, floor quotient, remainder with divisor’s sign |
| `negate` `abs` | `( n -- m )` | Change sign or take absolute value |
| `min` `max` | `( a b -- n )` | Smaller or larger numeric operand |
| `=` | `( a b -- flag )` | Structural equality |
| `<` `<=` `>` `>=` | `( a b -- flag )` | Numeric comparisons |

For inputs `-7 3`, floor division gives `-3` and remainder gives `2`. Arithmetic accepts integers and floats. Numeric strings require conversion in your host application.

## Stack and collection words

| Word | Effect | Word | Effect |
| --- | --- | --- | --- |
| `dup` | `( a -- a a )` | `drop` | `( a -- )` |
| `swap` | `( a b -- b a )` | `over` | `( a b -- a b a )` |
| `nip` | `( a b -- b )` | `tuck` | `( a b -- b a b )` |
| `rot` | `( a b c -- b c a )` | `count` | Push current depth |

`clear` and `clearstack` empty the stack. `reverse`, `shuffle`, and numeric `sort` reorder it. Numeric `sum`, `mean` (floor mean), and `minmax` preserve their inputs and append results. The last two require at least one input.

| Word | Stack effect | Access rule |
| --- | --- | --- |
| `get` | `( collection key -- value )` | Existing map key or nonnegative list index |
| `put` | `( map key value -- updated-map )` | Insert or replace a string key |
| `append` | `( list value -- updated-list )` | Append one element |

## Definitions and execution

`: name ... ;` defines a word. Self-recursion and forward references within a load are supported. `if ... else ... then` consumes a flag and selects a branch. The else branch is optional. `begin ... until` consumes a flag after each pass and repeats on false. `times ... repeat` consumes a nonnegative integer count. Blocks may nest.

`import name` loads `name.fs` from configured roots. Use `name.word` to call an export. Use `local : name ... ;` for a private helper. Duplicate definitions and unresolved references fail during loading.

The terminal adds `.` (pop and print), `stack` (display), `page` (reset display), `bye` (exit), and the help aliases `help`, `h`, `?`, `words`, `commands`, and `newwordl`.
