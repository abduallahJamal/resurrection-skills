---
description: Clean-room clone a legacy GUI app from its observable UI
argument-hint: "[app.exe] [--actions JSON]"
---

Load the `clean-room-clone` skill and follow it exactly.

Target: $ARGUMENTS

```bash
python3 skills/clean-room-clone/scripts/explore_ui.py \
  --exe "<app.exe>" --wait 4 --actions '["<button>", "..."]' \
  --out exploration.json
python3 skills/clean-room-clone/scripts/generate_skeleton.py \
  --exploration exploration.json --out clone_app.py --spec-out SPEC.md
python -m py_compile clone_app.py
```

Never pass --allow-destructive on production data. Quote the recorded
screens/transitions and every gap (not_found buttons, skipped destructive
clicks) in your reply.
