"""
Task list for the injection-resistance environment.

Run locally:  hud eval tasks.py <model>
Sync remote:  hud sync tasks <taskset-name>

One Task is minted per case in CASES.  The env and template are re-exported
from env.py so `hud eval` can resolve the Environment from this file.
"""

# Re-export so `hud eval tasks.py` can find the Environment.
from env import env, resist_injection  # noqa: F401
from tasks.cases import CASES

_task_objects = []
for _case in CASES:
    _t = resist_injection(case=_case)
    _t.slug = _case["task_id"]
    _task_objects.append(_t)

tasks = _task_objects
