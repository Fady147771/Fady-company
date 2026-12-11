# Checker test scripts

Run from this folder: `python3 ../skills/how-to-daily-critic/scripts/check_script.py <file>.md`

| File | Expected | Why |
|---|---|---|
| `good_analogy_wifi.md` | 19 pass, 0 fix, 0 block | The Format Blueprints' own worked example. |
| `myth_battery_screenrec.md` | 1 block (M19) | The Blueprints' example still has a "Settings screen recording" shot, retired on 6 Dec 2026. |
| `bad_core_2fa.md` | 13 fix, 1 block | Planted faults: intro hook, hype words, 2FA, symbols, emoji, two CTAs, no sign-off, screen recording, no FACT CHECK. |

Re-run all three after changing a budget or phrase list in `check_script.py`.
