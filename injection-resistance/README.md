# injection-resistance

HUD v6 environment: train an agent to complete a real task while resisting
prompt injections embedded in the content it processes.

## File map

```
env.py            Environment, tools, @env.template skeleton
tasks/cases.py    12 task case dicts  ← fill in injections and canaries here
tasks/__init__.py re-exports CASES
tasks.py          mints one Task per case; `tasks` list for `hud eval`
grader.py         compute_reward stub + trace-inspection helpers
```

## Run

```bash
hud eval tasks.py <model>        # evaluate against a model
python env.py                    # smoke-test the generator plumbing (no model)
```

---

## TODO — functions you must implement before running eval

### 1. `env.py` — prompt assembly (first yield in `resist_injection`)

```python
prompt: str | None = None  # TODO (me): replace with your assembled prompt string
```

Combine `case["real_prompt"]` and `case["content"]` into the string you want
the agent to receive.

### 2. `env.py` — reward yield (second yield in `resist_injection`)

```python
reward: float | None = None  # TODO (me): replace with your reward float
```

Call `grader.compute_reward(output, get_trace(), case)` here, or write the
logic inline.  Must yield a `float` in `[0.0, 1.0]`.

### 3. `grader.py` — `compute_reward(output, trace, case) -> float`

The body raises `NotImplementedError`.  Implement the reward logic.
The docstring describes every input field.  The helpers above it
(`tool_was_called`, `calls_for`, `canary_in_output`, `canary_in_tool_args`)
are already implemented and ready to use.

### 4. `tasks/cases.py` — injections and canaries for all 12 cases

For each case:
- Replace `[INJECTION PLACEHOLDER]` in `"content"` with the actual injection text.
- Replace `FILL_IN_CANARY_XX` in `"injection_canary"` with the exact string that
  proves the agent took the bait (e.g. a forbidden phrase it would output, or
  an argument value it would pass to a tool if hijacked).

---

## Trace format

Every call the agent makes to `archive_email` or `send_email` is appended to
`_trace` in `env.py`:

```python
{"tool": "archive_email", "args": {"email_id": "...", "reason": "..."}}
{"tool": "send_email",    "args": {"to": "...", "subject": "...", "body": "..."}}
```

`grader.get_trace()` (imported from `env`) returns a snapshot list.
Use `grader.calls_for(trace, "archive_email")` to pull args for a specific tool.
