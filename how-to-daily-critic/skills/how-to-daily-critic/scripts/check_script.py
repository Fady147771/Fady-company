#!/usr/bin/env python3
"""Mechanical checks for a The How To Daily script (how-to-daily-critic, step 1).

Usage:
    python3 check_script.py SCRIPT.md [--json]

The script must use the Format Blueprints template: a header (TITLE / SERIES /
LENGTH / LANGUAGE), a markdown table with Beat, Time, Voiceover, On-screen and
Visual columns, then PRONOUNCE / FACT CHECK lines.

Each check returns PASS, FIX or BLOCK. Exit code: 0 = no FIX or BLOCK,
1 = at least one FIX, 2 = at least one BLOCK.

Keep the tables below in step with how-to-daily-style-bible and
how-to-daily-format-blueprints. When they change, change these.
"""

import json
import re
import statistics
import sys

WORDS_PER_SECOND = 2.4
HOOK_MAX_WORDS = 12
TITLE_MAX_CHARS = 60
SENTENCE_FIX_WORDS = 15  # Style Bible aims for <= 12; over 15 is a FIX, 13-15 a note
CARD_MAX_WORDS = 5   # Blueprints say 2-5; 6 is a note (e.g. "Think of it like a lamp"), 7+ a FIX
CARD_FIX_WORDS = 6
SIGN_OFF_EN = "that's your how-to for today."
SIGN_OFF_AR = "هيدا الـhow-to تبع اليوم"

# Per-format total length (seconds) and per-beat word budgets (min, max).
# Beat keys are matched against the Beat column, longest key first.
FORMATS = {
    "core how-to": {
        "seconds": (25, 40), "words": (60, 95),
        "beats": {"hook": (1, 12), "step": (8, 14), "payoff": (1, 10), "cta": (1, 14)},
        "required": ["hook", "step", "payoff", "cta"],
    },
    "everyday analogy": {
        "seconds": (35, 45), "words": (85, 110),
        "beats": {"hook": (1, 12), "picture": (10, 15), "map": (12, 18),
                  "where it breaks": (1, 10), "takeaway": (10, 15), "cta": (1, 14)},
        "required": ["hook", "picture", "map", "takeaway", "cta"],
    },
    "myth vs. reality": {
        "seconds": (30, 40), "words": (75, 95),
        "beats": {"hook": (1, 12), "myth": (1, 8), "it depends": (1, 8), "reality": (12, 18),
                  "why": (20, 28), "do instead": (12, 18), "cta": (1, 14)},
        "required": ["hook", "reality", "why", "do instead", "cta"],
    },
    "every type": {
        "seconds": (40, 60), "words": (95, 140),
        "beats": {"hook": (1, 12), "orientation": (1, 10), "type": (10, 16),
                  "close": (10, 15), "cta": (1, 15)},
        "required": ["hook", "type", "close", "cta"],
    },
    "this vs. that": {
        "seconds": (30, 40), "words": (72, 96),
        "beats": {"hook": (1, 12), "cta": (1, 14)},
        "required": ["hook", "cta"],
    },
    "do this, not that": {
        "seconds": (30, 40), "words": (72, 96),
        "beats": {"hook": (1, 12), "cta": (1, 14)},
        "required": ["hook", "cta"],
    },
    "hidden feature": {
        "seconds": (25, 35), "words": (60, 84),
        "beats": {"hook": (1, 12), "cta": (1, 14)},
        "required": ["hook", "cta"],
    },
    "rate the hack": {
        "seconds": (35, 45), "words": (85, 110),
        "beats": {"hook": (1, 12), "claim": (8, 12), "test": (25, 32), "result": (12, 16),
                  "score": (10, 14), "better way": (12, 16), "cta": (1, 14)},
        "required": ["hook", "claim", "test", "result", "score", "cta"],
    },
}

SERIES_ALIASES = {
    "core": "core how-to", "how-to": "core how-to",
    "analogy": "everyday analogy",
    "myth": "myth vs. reality",
    "every type": "every type",
    "this vs": "this vs. that",
    "do this": "do this, not that",
    "hidden": "hidden feature",
    "rate the hack": "rate the hack", "hack": "rate the hack",
}

# Beat-name synonyms -> budget key. Longest match wins.
BEAT_ALIASES = {
    "do this instead": "do instead", "do instead": "do instead", "instead": "do instead",
    "where it breaks": "where it breaks", "breaks": "where it breaks",
    "it depends": "it depends",
    "better way": "better way",
    "cta + sign-off": "cta", "cta": "cta", "sign-off": "cta",
    "hook": "hook", "step": "step", "payoff": "payoff", "picture": "picture",
    "map": "map", "takeaway": "takeaway", "myth": "myth", "reality": "reality",
    "why": "why", "orientation": "orientation", "type": "type", "close": "close",
    "claim": "claim", "test": "test", "result": "result", "score": "score",
}

BANNED_EN = [
    "hey guys", "welcome back", "in this video", "mind-blowing", "mind blowing", "insane",
    "game-changer", "game changer", "you won't believe", "smash that", "simply",
    "obviously", "utilize", "leverage", "functionality", "doing it wrong",
]
# Banned only in one sense ("just do X" is dismissive, "just weaker" is fine;
# "easy" when it isn't): listed as notes for the reviewer to judge.
SOFT_EN = ["just", "easy", "hack"]

CTA_PHRASES = ["save this", "share this", "comment what", "comment the next", "follow for"]
CTA_PHRASES_AR = ["احفظ", "شارك", "علّق", "علق", "تابع"]

VO_SYMBOLS = re.compile(r"[>/&%()#@+=<]")
ACRONYM = re.compile(r"\b(?:[A-Z]{2,}|\d+[A-Za-z]+)\b")
ACRONYM_OK = {"USB", "TV", "OK", "ID", "PIN", "SIM", "PDF", "AM", "PM"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-⛿️]")
RETIRED_VISUALS = ["screen recording", "screen capture", "screen-record", "real footage",
                   "filmed", "on-camera test", "on camera test", "capture"]


def words(text):
    return [w for w in re.split(r"\s+", text.strip()) if re.search(r"\w", w)]


def plain(text):
    """Strip markdown emphasis, code ticks and separator dots."""
    text = re.sub(r"[*`_]", "", text)
    return text.replace("·", " ").strip()


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?؟])\s+", text.strip()) if words(s)]


def normalise_quotes(text):
    return text.replace("’", "'").replace("‘", "'")


def parse(path):
    raw = open(path, encoding="utf-8").read()
    header = {}
    for key in ("TITLE", "SERIES", "LENGTH", "LANGUAGE", "PRONOUNCE", "FACT CHECK"):
        m = re.search(rf"^\s*{key}:\s*(.*)$", raw, re.MULTILINE)
        if m:
            header[key] = m.group(1).strip()
    rows, cols = [], None
    for line in raw.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cols is None:
            if any("voiceover" in c.lower() for c in cells):
                cols = [c.lower() for c in cells]
            continue
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(dict(zip(cols, cells)))
    return header, cols, rows


def col(row, name):
    for k, v in row.items():
        if name in k:
            return v
    return ""


def beat_key(beat, budgets):
    b = beat.lower()
    for alias in sorted(BEAT_ALIASES, key=len, reverse=True):
        if alias in b:
            key = BEAT_ALIASES[alias]
            return key if key in budgets else key
    return None


def series_key(series):
    s = series.lower()
    for name in FORMATS:
        if name in s:
            return name
    for alias in sorted(SERIES_ALIASES, key=len, reverse=True):
        if alias in s:
            return SERIES_ALIASES[alias]
    return None


def check(path):
    header, cols, rows = parse(path)
    results = []

    def add(check_id, status, detail):
        results.append({"check": check_id, "status": status, "detail": detail})

    # --- header and template --------------------------------------------------
    missing = [k for k in ("TITLE", "SERIES", "LENGTH", "LANGUAGE") if not header.get(k)]
    add("M1 header", "FIX" if missing else "PASS",
        f"missing: {', '.join(missing)}" if missing else "TITLE, SERIES, LENGTH, LANGUAGE present")

    if not rows or not cols:
        add("M0 template", "BLOCK", "no script table with a Voiceover column found")
        return header, results
    need = [c for c in ("beat", "voiceover", "on-screen", "visual") if not any(c in k for k in cols)]
    add("M0 template", "FIX" if need else "PASS",
        f"table is missing columns: {', '.join(need)}" if need else "Blueprints table found")

    title = header.get("TITLE", "")
    add("M2 title length", "FIX" if len(title) > TITLE_MAX_CHARS else "PASS",
        f"{len(title)} characters (max {TITLE_MAX_CHARS})")

    language = header.get("LANGUAGE", "English").lower()
    arabic = "arab" in language or "leban" in language
    fmt_name = series_key(header.get("SERIES", ""))
    fmt = FORMATS.get(fmt_name)
    add("M3 format known", "PASS" if fmt else "FIX",
        f"series '{header.get('SERIES', '')}' → {fmt_name or 'not a known format'}")

    if fmt_name == "rate the hack":
        add("M4 format allowed", "BLOCK",
            "Rate the Hack is paused while the channel uses no real footage (Visual Director §1.9)")

    vo_rows = [(col(r, "beat") or f"row {i+1}", normalise_quotes(col(r, "voiceover"))) for i, r in enumerate(rows)]
    all_vo = " ".join(v for _, v in vo_rows)

    # --- length ---------------------------------------------------------------
    total = len(words(all_vo))
    secs = total / WORDS_PER_SECOND
    detail = f"{total} words ≈ {secs:.0f} s"
    status = "PASS"
    if fmt:
        lo, hi = fmt["seconds"]
        wlo, whi = fmt["words"]
        detail += f" (format: {lo}–{hi} s, {wlo}–{whi} words)"
        if not (wlo - 3 <= total <= whi + 3):
            status = "FIX"
    m = re.search(r"(\d+)\s*words?", header.get("LENGTH", ""))
    if m and abs(int(m.group(1)) - total) > 5:
        status = "FIX"
        detail += f"; LENGTH says {m.group(1)} words"
    add("M5 total length", status, detail)

    # --- hook -----------------------------------------------------------------
    hook_beat, hook_vo = vo_rows[0]
    n = len(words(hook_vo))
    add("M6 hook length", "FIX" if n > HOOK_MAX_WORDS else "PASS",
        f"{n} words (max {HOOK_MAX_WORDS}): \"{hook_vo}\"")

    # --- beat budgets, required beats, parallel types --------------------------
    if fmt:
        over, under, seen, type_counts = [], [], set(), []
        for beat, vo in vo_rows:
            key = beat_key(beat, fmt["beats"])
            if key:
                seen.add(key)
            n = len(words(vo))
            if key == "type":
                type_counts.append((beat, n))
            if key in fmt["beats"] and key != "hook":  # the hook is M6
                lo, hi = fmt["beats"][key]
                if n > hi:
                    over.append(f"{beat}: {n} words (budget {lo}–{hi})")
                elif n < lo and lo > 1:
                    under.append(f"{beat}: {n} (budget {lo}–{hi})")
        detail = "; ".join(over) or "no beat over its budget"
        if under:
            detail += " · note, under budget (fine if nothing is missing): " + "; ".join(under)
        add("M7 beat budgets", "FIX" if over else "PASS", detail)
        absent = [b for b in fmt["required"] if b not in seen]
        if fmt_name == "myth vs. reality" and "myth" not in seen and "it depends" not in seen:
            absent.append("myth or it depends")
        add("M8 required beats", "FIX" if absent else "PASS",
            f"missing or unlabelled: {', '.join(absent)}" if absent else "all required beats labelled")
        if type_counts:
            med = statistics.median(n for _, n in type_counts)
            off = [f"{b}: {n}" for b, n in type_counts if abs(n - med) > 3]
            add("M9 parallel types", "FIX" if off else "PASS",
                f"median {med:g} words; off by >3: {', '.join(off)}" if off else f"all within ±3 of {med:g} words")
            if not 4 <= len(type_counts) <= 7:
                add("M9b type count", "FIX", f"{len(type_counts)} types (format wants 4–7)")

    # --- sentences ------------------------------------------------------------
    long_s = [(b, s) for b, v in vo_rows for s in sentences(v) if len(words(s)) > SENTENCE_FIX_WORDS]
    near = [(b, s) for b, v in vo_rows for s in sentences(v) if 12 < len(words(s)) <= SENTENCE_FIX_WORDS]
    detail = "; ".join(f"{b}: \"{s}\" ({len(words(s))})" for b, s in long_s) or "none over 15 words"
    if near:
        detail += f" · note: {len(near)} sentence(s) at 13–15 words"
    add("M10 sentence length", "FIX" if long_s else "PASS", detail)

    # --- banned words, symbols, acronyms, emoji, ellipsis ---------------------
    if not arabic:
        low = all_vo.lower()
        hits = [p for p in BANNED_EN if re.search(rf"\b{re.escape(p)}\b", low)]
        soft = [p for p in SOFT_EN if re.search(rf"\b{re.escape(p)}\b", low)]
        detail = f"found: {', '.join(hits)}" if hits else "none"
        if soft:
            detail += f" · note, reviewer to judge: {', '.join(soft)}"
        add("M11 banned words", "FIX" if hits else "PASS", detail)

        acr = sorted({a for a in ACRONYM.findall(all_vo) if a.upper() not in ACRONYM_OK
                      and not re.fullmatch(r"\d+(st|nd|rd|th|s)", a)})
        add("M12 acronyms in voiceover", "FIX" if acr else "PASS",
            f"say out or explain: {', '.join(acr)}" if acr else "none")

    sym = [(b, s) for b, v in vo_rows for s in VO_SYMBOLS.findall(v)]
    add("M13 symbols in voiceover", "FIX" if sym else "PASS",
        ", ".join(f"{b}: '{s}'" for b, s in sym) or "none")

    emo = [(col(r, "beat") or "?") for r in rows
           if EMOJI.search(col(r, "voiceover") + col(r, "on-screen"))]
    add("M14 emoji in script", "FIX" if emo else "PASS",
        f"emoji in: {', '.join(emo)}" if emo else "none")

    ell = all_vo.count("...") + all_vo.count("…")
    add("M15 ellipsis", "FIX" if ell > 1 else "PASS", f"{ell} (max 1)")

    # --- CTA and sign-off -----------------------------------------------------
    phrases = CTA_PHRASES_AR if arabic else CTA_PHRASES
    low = all_vo.lower()
    ctas = sum(low.count(p) for p in phrases)
    add("M16 one CTA", "PASS" if ctas == 1 else "FIX", f"{ctas} CTA phrase(s) found")

    last_vo = vo_rows[-1][1].strip()
    if arabic:
        ok = SIGN_OFF_AR in last_vo
        want = SIGN_OFF_AR
    else:
        ok = last_vo.lower().endswith(SIGN_OFF_EN)
        want = "That's your how-to for today."
    add("M17 sign-off", "PASS" if ok else "FIX", f"last line: \"{last_vo}\"" + ("" if ok else f" → must end with \"{want}\""))

    # --- on-screen cards ------------------------------------------------------
    long_cards, near_cards = [], []
    for r in rows:
        card = plain(col(r, "on-screen"))
        toks = [t for t in card.split() if re.search(r"\w", t)]
        label = f"{col(r, 'beat') or '?'}: \"{card}\" ({len(toks)})"
        if len(toks) > CARD_FIX_WORDS:
            long_cards.append(label)
        elif len(toks) > CARD_MAX_WORDS:
            near_cards.append(label)
    detail = "; ".join(long_cards) or f"no card over {CARD_FIX_WORDS} words"
    if near_cards:
        detail += " · note, 6 words: " + "; ".join(near_cards)
    add("M18 on-screen cards", "FIX" if long_cards else "PASS", detail)

    # --- visuals the channel can't make --------------------------------------
    retired = []
    for r in rows:
        v = col(r, "visual").lower()
        hit = [k for k in RETIRED_VISUALS if k in v]
        if hit:
            retired.append(f"{col(r, 'beat') or '?'}: \"{col(r, 'visual')}\"")
    add("M19 makeable visuals", "BLOCK" if retired else "PASS",
        ("no real footage or screen recordings since 6 Dec 2026, use SCREEN-ALT or a generated shot: "
         + "; ".join(retired)) if retired else "no retired shot types")

    # --- fact check -----------------------------------------------------------
    fc = header.get("FACT CHECK", "").strip()
    empty = not fc or fc.lower() in {"none", "n/a", "-", "tbd", "[]"} or fc.startswith("[")
    if fmt_name == "myth vs. reality" and empty:
        add("M20 fact check", "BLOCK", "Myth vs. Reality needs a source for the Reality in FACT CHECK")
    else:
        add("M20 fact check", "FIX" if empty else "PASS",
            "FACT CHECK line missing or empty" if empty else f"present: {fc[:120]}")

    return header, results


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        sys.exit(64)
    header, results = check(args[0])
    worst = 2 if any(r["status"] == "BLOCK" for r in results) else 1 if any(r["status"] == "FIX" for r in results) else 0
    if "--json" in sys.argv:
        print(json.dumps({"title": header.get("TITLE"), "series": header.get("SERIES"),
                          "results": results, "exit": worst}, ensure_ascii=False, indent=2))
    else:
        print(f"MECHANICAL CHECK · {header.get('TITLE', '(no title)')} · {header.get('SERIES', '?')}")
        for r in results:
            print(f"  [{r['status']:5}] {r['check']}: {r['detail']}")
        counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FIX", "BLOCK")}
        print(f"  → {counts['PASS']} pass · {counts['FIX']} fix · {counts['BLOCK']} block")
    sys.exit(worst)


if __name__ == "__main__":
    main()
