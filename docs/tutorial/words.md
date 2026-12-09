# Define words and control flow

A colon begins a definition. Give the word a name, write its body, and close it with a semicolon. Put whitespace around both delimiters.

```forth
: square dup * ;
: magnitude dup 0 < if negate then ;
-4 magnitude square .
```

This prints `16`. In `magnitude`, the comparison consumes one copy of the number. The original stays on the stack while `if` consumes the comparison flag.

## Count repetitions

```forth
: double 2 * ;
3 4 times double repeat .
```

The initial value is 3. The count is 4. Each pass doubles the current value, so the program prints `48`. A count of zero skips the body.

## Stop on a condition

```forth
: countdown begin dup . 1 - dup 0 = until drop ;
3 countdown
```

This prints `3`, `2`, and `1` on separate lines. The test comes after the body, so the body always runs at least once. This word expects a positive starting integer. Try changing the starting value to `1` and tracing the last pass.
