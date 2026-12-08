"""Reusable gilded Rolling Program Scroll overlay generator for Blender 3D concert videos."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any

RSVG_BIN = "/usr/bin/rsvg-convert"

# Concise human-readable section crests, mathematical meaning & visual stage guides for Riemann Symphony
RIEMANN_SECTION_NOTES: dict[str, dict[str, Any]] = {
    "I.1": {
        "crest": "I.1  THE PRIMES (CURIOSITY)",
        "comma": "k = 0  (Natural Matrix)",
        "scroll": (
            "Asymmetric 5 + 7 beat curiosity hook — irreducible building blocks of arithmetic emerge in bright "
            "4:5:6:7:9:11 chamber harmonies as primes defy regular barlines."
        ),
        "guide": "Stage: Strings, Piano, Harp & Woodwinds  •  Astrolabe of 53 (right): prime harmonic intervals 5:4, 7:4, 11:8",
    },
    "I.2": {
        "crest": "I.2  SIEVE OF ERATOSTHENES",
        "comma": "k = 0  •  53-EDO Timpani Enter",
        "scroll": (
            "Cross-stage hockets cross out composite multiples in 5 & 7-beat cycles while higher prime overtones "
            "(11, 13, 17, 19) ring across strings, winds & copper timpani."
        ),
        "guide": "Stage: Timpani rise on rear lift  •  Watch composite beats cancel as exposed prime steps shimmer",
    },
    "I.3": {
        "crest": "I.3  THE EULER PRODUCT",
        "comma": "k = 0 → +1 → 0  (Modulation)",
        "scroll": (
            "Euler's 1737 identity (Σ n⁻ˢ = Π (1 − p⁻ˢ)⁻¹) turns chaos of primes into sparkling orchestral "
            "convergence across 53-EDO French horns, winds, strings & Bosanquet piano."
        ),
        "guide": "Stage: French Horn & Winds weave countermelodies  •  Astrolabe polygons lock into consonant triads",
    },
    "I.4": {
        "crest": "I.4  ASYMPTOTIC MYSTERY (x / ln x)",
        "comma": "k = 0  •  Portal to Re(s) = 1",
        "scroll": (
            "The Prime Number Theorem emerges from widening string mist — as primes thin slowly at infinity, "
            "tremolo strings open a shimmering portal toward the simple pole at Re(s) = 1."
        ),
        "guide": "Stage: Tremolo Strings sweep inward  •  Astrolabe Vernier tracks asymptotic harmonic drift",
    },
    "II.1": {
        "crest": "II.1  POLE Re(s) = 1",
        "comma": "53-EDO Diesis Rotations",
        "scroll": (
            "Harmonic divergence at s = 1 lifts the harmonic series into the complex plane via analytic continuation, "
            "rotating chords smoothly around microtonal 53-EDO dieses (22.6 cents)."
        ),
        "guide": "Stage: Chamber textures turn iridescent  •  Clock hands step cleanly by single 53-EDO diesis intervals",
    },
    "II.2": {
        "crest": "II.2  CRITICAL STRIP",
        "comma": "0 < Re(s) < 1  •  Comma Glide",
        "scroll": (
            "Suspended inside 0 < Re(s) < 1 where zeta hides its secrets — woodwinds & strings float across "
            "enharmonic syntonic commas between rival tonal poles."
        ),
        "guide": "Stage: Comma Vernier pivots subtly  •  Woodwinds & Viol Duo trace microtonal reflections",
    },
    "II.3": {
        "crest": "II.3  MIRROR  ξ(s) = ξ(1 − s)",
        "comma": "Exact Mirror Symmetry",
        "scroll": (
            "Riemann's functional reflection pairs every voice around Re(s) = 1/2 — ascending harmonic wedges fold "
            "into exact interval inversion and rhythmic palindrome across the orchestra."
        ),
        "guide": "Stage: Mirror Wedge symmetry spans Viol & Harp  •  Astrolabe chord vertices invert across 1:1",
    },
    "II.4": {
        "crest": "II.4  FIRST ZERO (t₁ = 14.13)",
        "comma": "k = 0  •  Hushed Convergence",
        "scroll": (
            "Phase interference cancels at the very first zero along the critical line (1/2 + 14.1347i), folding the "
            "entire orchestra inward to hushed 66 BPM stillness."
        ),
        "guide": "Stage: Solo Viol, Flute & Harp converge softly toward silence along the Re(s) = 1/2 floor meridian",
    },
    "III.1": {
        "crest": "III.1  C-MINOR PASSACAGLIA",
        "comma": "k = 0 → +1  (PNT 1896)",
        "scroll": (
            "Hadamard & de la Vallée Poussin (1896) conquer the boundary Re(s) = 1 — Trombones & low strings ground a "
            "relentless C-minor passacaglia ascending through syntonic comma shift k = +1."
        ),
        "guide": "Stage: Full brass weight enters  •  53-EDO passacaglia bass anchors the Astrolabe Vernier at k = +1",
    },
    "III.2": {
        "crest": "III.2  FUGATO & PARITY BARRIER",
        "comma": "k = +1 → +2  (Selberg Barrier)",
        "scroll": (
            "Rigorous four-voice counterpoint drives higher into the critical strip until Selberg's parity barrier "
            "snaps textures back into subito pp whisper, forcing comma shift k = +2."
        ),
        "guide": "Stage: Fugato leaps between Piano, Winds & Viol  •  Harp plucks shimmer through the parity barrier",
    },
    "III.3": {
        "crest": "III.3  PAIR CORRELATION (GUE)",
        "comma": "k = +2 → +3  •  GUE Riff",
        "scroll": (
            "Zero spacings of zeta mirror eigenvalue statistics of random Hermitian matrices (GUE) — surging 136 BPM "
            "polyrhythms expose hidden level repulsion along the critical line."
        ),
        "guide": "Stage: Energetic cross-rhythms ignite Guitar, Strings & Horns  •  Comma Vernier climbs to k = +3",
    },
    "III.4": {
        "crest": "III.4  UNRESOLVED SUMMIT",
        "comma": "k = +3  •  G+++7 Freeze",
        "scroll": (
            "Human mathematics strains upward to k = +3 harmonic brilliance, only to freeze suspended on an unresolved "
            "step-24 dominant seventh chord — awaiting insight beyond mortal reach."
        ),
        "guide": "Stage: Orchestra holds breathless harmonic tension beneath the amphitheater moonlight",
    },
    "IV.1": {
        "crest": "IV.1  THE HERALD",
        "comma": "k = +2  •  Zero-Free Strips",
        "scroll": (
            "The Herald rises center stage — carving cold, diamond-sharp paths through previously forbidden zones "
            "of the critical strip at breathless 152 BPM momentum."
        ),
        "guide": "Stage: Center-left cyan Herald icosahedron awakens on its octagonal plinth lift",
    },
    "IV.2": {
        "crest": "IV.2  THE ORACLE",
        "comma": "k = +3  •  Critical Line Mirror",
        "scroll": (
            "The Oracle joins along Re(s) = 1/2 — interlocking Prime Curiosity, Functional Mirror Wedge, and "
            "Pair-Correlation motifs into unified 168 BPM resonance ahead of the grand proof."
        ),
        "guide": "Stage Guide: Herald & Oracle mirror beam links center stage  •  Astrolabe (right) plots live polyphonic ratios",
    },
    "IV.3": {
        "crest": "IV.3  TRIUMPH OF THE PROOF",
        "comma": "k = 0  •  Grand 53-EDO Tutti",
        "scroll": (
            "The 3-Tower Cathedral Pipe Organ awakens in warm golden floodlight — uniting all 17 voices, "
            "Timpani, Herald & Oracle in 53-EDO just-intonation celebration along the proven Critical Line."
        ),
        "guide": "Stage Guide: 3-Tower Organ illuminates behind Timpani  •  Astrolabe Clock renders grand chord polygons",
    },
    "IV.4": {
        "crest": "IV.4  EPILOGUE — FAREWELL",
        "comma": "16:15 & −1 Comma Halo",
        "scroll": (
            "The victory belongs to synthetic insight — Cello, English Horn, Viola & Piano bid a bittersweet 52 BPM "
            "human farewell as brass, organ & harp retreat beneath an eternal harmonic halo."
        ),
        "guide": "Stage Guide: Mobile sections descend into silence  •  Only Oracle, Piano, Strings & English Horn remain",
    },
}

SHODORITU_SECTION_NOTES: dict[str, dict[str, Any]] = {
    "grishmo": {
        "crest": "I. GRISHMO (গ্রীষ্ম)",
        "comma": "Raga Bhairav • Kalboishakhi",
        "scroll": (
            "Scorching summer dusk shatters into a swirling Kalboishakhi nor'wester over the Padma — "
            "22-shruti Sitar, Ektara drone, Bansuri & storm brass ignite across 53-EDO microtones."
        ),
        "guide": "Stage: Terracotta River Ghat  •  Storm-whipped Bengal palms & lightning  •  Sitar, Ektara & Astrolabe (right)",
    },
    "borsha": {
        "crest": "II. BORSHA (বর্ষা)",
        "comma": "Megh Malhar • Monsoon Rain",
        "scroll": (
            "Silver monsoon downpour sweeps across glistening terracotta arches as Megh Malhar longing "
            "rings through singing Cello, Sitar, Celesta raindrops, Harp & distant thunder."
        ),
        "guide": "Stage: Rain-slick courtyard & puddle ripples  •  Warm brass prodip lamps shelter Cello, Sitar & Celesta",
    },
    "shorot": {
        "crest": "III. SHOROT (শরৎ)",
        "comma": "Raga Yaman • Bhatiali River",
        "scroll": (
            "Crisp azure autumn skies crown feathery white Kashful reeds swaying beside a drifting "
            "Bhatiali boat — luminous Harp, Velvet Flute & Bengal Dotara shimmer over turquoise water."
        ),
        "guide": "Stage: Sunlit Kashful riverbank & Bhatiali boat  •  Harp, Velvet Flute & Dotara trace Raga Yaman",
    },
    "hemonto": {
        "crest": "IV. HEMONTO (হেমন্ত)",
        "comma": "Raga Khamaj • Baul Harvest",
        "scroll": (
            "Honeyed golden-hour sunset gilds ripe swaying paddy fields as wandering Baul spirit awakens "
            "gourd Ektara & 4-string Dotara alongside warm English Horn & French Horn."
        ),
        "guide": "Stage: Golden harvest paddy & glowing terracotta lanterns  •  Baul Ektara, Dotara, English Horn & French Horn",
    },
    "sheet": {
        "crest": "V. SHEET (শীত)",
        "comma": "Raga Bhairavi • Winter Mist",
        "scroll": (
            "Silver-blue winter dawn mist drifts over a mirror-still river beneath frost-kissed stone "
            "lanterns — meditative Cello, crystalline Celesta & Harp float through Raga Bhairavi."
        ),
        "guide": "Stage: Silver river mist & frost-dew motes  •  Cello, Celesta & Harp softly lit in frosted colonnade",
    },
    "boshonto": {
        "crest": "VI. BOSHONTO (বসন্ত)",
        "comma": "Raga Basant • Eternal Return",
        "scroll": (
            "Rose-gold spring sunrise bursts through crimson Krishnachura arches in swirling petal "
            "sunbeams — Sitar, Velvet Flute, Violin & Bosanquet Piano complete the cycle back to Sa."
        ),
        "guide": "Stage: Crimson Krishnachura arches & swirling petals  •  Sitar, Velvet Flute, Violin & Grand Piano",
    },
}

_SHODORITU_ROMAN_TO_KEY: dict[str, str] = {
    "I.": "grishmo",
    "II.": "borsha",
    "III.": "shorot",
    "IV.": "hemonto",
    "V.": "sheet",
    "VI.": "boshonto",
}

TRACK_DISPLAY_NAMES: dict[str, str] = {
    "church_organ": "Pipe Organ",
    "ai_strip": "Herald",
    "ai_architect": "Oracle",
    "timpani": "Timpani",
    "piano": "Piano",
    "harp": "Harp",
    "viola": "Viola",
    "cello": "Cello",
    "violin": "Violin",
    "contrabass": "Contrabass",
    "slow_strings": "Slow Str.",
    "string_ensemble": "Strings",
    "tremolo_strings": "Tremolo Str.",
    "pizzicato": "Pizzicato",
    "flute": "Flute",
    "bansuri": "Bansuri",
    "celesta": "Celesta",
    "clarinet": "Clarinet",
    "english_horn": "Eng. Horn",
    "bassoon": "Bassoon",
    "french_horn": "Fr. Horn",
    "trombone": "Trombone",
    "sitar": "Sitar",
    "ektara": "Ektara",
    "dotara": "Dotara",
}


def _beat_to_sec_fn(tempo_list: list[dict[str, Any]]):
    tmap = sorted(tempo_list or [{"beat": 0.0, "bpm": 120.0}], key=lambda x: float(x["beat"]))

    def _b2s(beat: float) -> float:
        sec = 0.0
        for i in range(len(tmap)):
            b0 = float(tmap[i]["beat"])
            bpm0 = max(1.0, float(tmap[i]["bpm"]))
            if i + 1 < len(tmap):
                b1 = float(tmap[i + 1]["beat"])
                if beat <= b1:
                    return sec + (beat - b0) * 60.0 / bpm0
                sec += (b1 - b0) * 60.0 / bpm0
            else:
                return sec + (beat - b0) * 60.0 / bpm0
        return sec

    return _b2s


def _bpm_at_sec(tempo_secs: list[tuple[float, float]], abs_s: float) -> float:
    cur_bpm = tempo_secs[0][1] if tempo_secs else 120.0
    for ts, bpm in tempo_secs:
        if ts <= abs_s + 1e-4:
            cur_bpm = bpm
        else:
            break
    return cur_bpm


def _fmt_mmss(sec: float) -> str:
    sec_i = max(0, int(math.floor(sec + 1e-4)))
    return f"{sec_i // 60:02d}:{sec_i % 60:02d}"


def _fmt_ass_ts(sec: float) -> str:
    cs_total = max(0, int(round(sec * 100.0)))
    cs = cs_total % 100
    s_total = cs_total // 100
    s = s_total % 60
    m = (s_total // 60) % 60
    h = s_total // 3600
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean_ass_text(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


def build_scroll_spec(
    score_path: str | Path,
    *,
    start_s: float,
    dur_s: float,
    total_score_dur_s: float | None = None,
    custom_notes: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Extract active sections, BPM, ensembles, and scrolling commentary for any [start_s, start_s+dur_s] slice."""
    path = Path(score_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    tempo_map = sorted(data.get("tempo", [{"beat": 0.0, "bpm": 120.0}]), key=lambda x: float(x["beat"]))
    b2s = _beat_to_sec_fn(tempo_map)
    tempo_secs = [(b2s(float(entry["beat"])), float(entry["bpm"])) for entry in tempo_map]

    # Compute total duration of full score cleanly from max note end if omitted
    max_note_s = 0.0
    note_spans: list[tuple[float, float, str]] = []
    for trk in data.get("tracks", []):
        tid = str(trk.get("id", trk.get("instrument", "")))
        for n in trk.get("notes", []):
            if "start_s" in n:
                s0 = float(n["start_s"])
                s1 = float(n.get("end_s", s0 + float(n.get("dur_s", 0.4))))
            else:
                b0 = float(n.get("beat", 0.0))
                bd = float(n.get("dur", 0.4))
                s0 = b2s(b0)
                s1 = b2s(b0 + bd)
            if s1 > max_note_s:
                max_note_s = s1
            if s1 >= start_s - 0.25 and s0 <= start_s + dur_s + 0.25:
                note_spans.append((s0, s1, tid))

    score_dur_s = float(total_score_dur_s) if total_score_dur_s else max(max_note_s, start_s + dur_s)
    notes_dict = custom_notes if custom_notes is not None else RIEMANN_SECTION_NOTES

    raw_secs = data.get("sections", [])
    abs_sections: list[dict[str, Any]] = []
    for idx, sec in enumerate(raw_secs):
        sec_s0 = b2s(float(sec.get("beat", 0.0)))
        sec_s1 = b2s(float(raw_secs[idx + 1].get("beat", 0.0))) if idx + 1 < len(raw_secs) else score_dur_s + 2.0
        title = str(sec.get("title", f"Section {idx + 1}"))
        prefix = title.split()[0] if title.split() else ""
        meta = notes_dict.get(prefix, {})

        crest = meta.get("crest") or title.split("—")[0].strip().upper()
        comma = meta.get("comma") or "53-EDO Just Intonation"
        scroll_txt = meta.get("scroll") or title
        guide_txt = meta.get("guide") or str(data.get("description", ""))[:110]
        abs_sections.append(
            {
                "abs_start_s": sec_s0,
                "abs_end_s": sec_s1,
                "crest": crest,
                "comma": comma,
                "scroll": scroll_txt,
                "guide": guide_txt,
            }
        )

    if not abs_sections:
        abs_sections = [
            {
                "abs_start_s": 0.0,
                "abs_end_s": score_dur_s + 2.0,
                "crest": str(data.get("title", "53-EDO SYMPHONY")).upper(),
                "comma": "53-EDO Just Intonation",
                "scroll": str(data.get("description", data.get("title", ""))),
                "guide": "Live 3D Concert Amphitheater  •  Astrolabe of 53 harmonic clock (right)",
            }
        ]

    # Intersect sections with [start_s, start_s + dur_s]
    win_end_s = start_s + dur_s
    sections_in_window: list[dict[str, Any]] = []
    for sec in abs_sections:
        s0 = max(start_s, float(sec["abs_start_s"]))
        s1 = min(win_end_s, float(sec["abs_end_s"]))
        if s1 - s0 > 0.05:
            mid_abs = 0.5 * (s0 + s1)
            bpm = _bpm_at_sec(tempo_secs, mid_abs)
            sections_in_window.append(
                {
                    "rel_start_s": s0 - start_s,
                    "rel_end_s": s1 - start_s,
                    "crest": sec["crest"],
                    "telemetry": f"{int(round(bpm))} BPM  •  53-EDO  •  {sec['comma']}",
                    "scroll": sec["scroll"],
                    "guide": sec["guide"],
                }
            )

    # Active ensembles sampled in 2.0s windows (concise readout of who is sounding right now)
    step_s = 2.0
    ensemble_buckets: list[dict[str, Any]] = []
    t_cur = 0.0
    priority_order = [
        "church_organ",
        "ai_strip",
        "ai_architect",
        "timpani",
        "sitar",
        "ektara",
        "dotara",
        "bansuri",
        "celesta",
        "piano",
        "harp",
        "french_horn",
        "trombone",
        "cello",
        "viola",
        "violin",
        "contrabass",
        "slow_strings",
        "string_ensemble",
        "tremolo_strings",
        "pizzicato",
        "flute",
        "clarinet",
        "english_horn",
        "bassoon",
    ]
    while t_cur < dur_s - 0.05:
        b_abs0 = start_s + t_cur
        b_abs1 = min(win_end_s, b_abs0 + step_s)
        active_ids = {tid for (ns0, ns1, tid) in note_spans if ns1 > b_abs0 and ns0 < b_abs1}
        ordered = [TRACK_DISPLAY_NAMES.get(tid, tid.title()) for tid in priority_order if tid in active_ids]
        # Collapse full orchestral sub-groups gracefully when huge Tutti plays so it never overflows width
        if len(ordered) > 6:
            has_strings = any(k in active_ids for k in ("cello", "viola", "violin", "contrabass", "slow_strings", "string_ensemble", "tremolo_strings"))
            has_winds = any(k in active_ids for k in ("flute", "bansuri", "clarinet", "english_horn", "bassoon", "french_horn", "trombone"))
            compact: list[str] = []
            for tid in ("church_organ", "ai_strip", "ai_architect", "timpani", "sitar", "ektara", "dotara", "celesta", "piano", "harp"):
                if tid in active_ids:
                    compact.append(TRACK_DISPLAY_NAMES[tid])
            if has_winds:
                compact.append("Winds/Brass")
            if has_strings:
                compact.append("Strings")
            if "pizzicato" in active_ids:
                compact.append("Pizzicato")
            ordered = compact
        label = " • ".join(ordered[:6]) if ordered else "Silent Resonance"
        ensemble_buckets.append(
            {
                "rel_start_s": t_cur,
                "rel_end_s": min(dur_s, t_cur + step_s),
                "label": f"VOICES: {label}",
            }
        )
        t_cur += step_s

    return {
        "title": str(data.get("title", "53-EDO Symphony")),
        "start_s": float(start_s),
        "dur_s": float(dur_s),
        "total_score_dur_s": float(score_dur_s),
        "sections": sections_in_window,
        "ensembles": ensemble_buckets,
    }


def build_shodoritu_scroll_spec(
    season_key: str,
    start_s: float,
    dur_s: float,
    score_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build Rolling Program Scroll spec for Shodoritu (Six Seasons of Bangladesh in 53-EDO)."""
    key = season_key.strip().lower()
    if key not in SHODORITU_SECTION_NOTES:
        raise ValueError(f"Unknown Shodoritu season_key {season_key!r}; expected one of {sorted(SHODORITU_SECTION_NOTES)}")

    resolved_score = Path(score_path) if score_path is not None else (Path(__file__).resolve().parents[1] / "scores" / "shodoritu_6min.json")
    roman_notes = {roman: SHODORITU_SECTION_NOTES[skey] for roman, skey in _SHODORITU_ROMAN_TO_KEY.items()}

    spec = build_scroll_spec(
        resolved_score,
        start_s=float(start_s),
        dur_s=float(dur_s),
        total_score_dur_s=360.124,
        custom_notes=roman_notes,
    )

    # Guarantee season_key's crest/notes appear even if a clip spans near a boundary or custom time window
    meta = SHODORITU_SECTION_NOTES[key]
    if not spec.get("sections"):
        spec["sections"] = [
            {
                "rel_start_s": 0.0,
                "rel_end_s": float(dur_s),
                "crest": meta["crest"],
                "telemetry": f"78 BPM  •  53-EDO  •  {meta['comma']}",
                "scroll": meta["scroll"],
                "guide": meta["guide"],
            }
        ]
    else:
        for sec in spec["sections"]:
            if not sec.get("crest"):
                sec["crest"] = meta["crest"]
    return spec


def build_shodoritu_full_scroll_spec(
    score_path: str | Path | None = None,
    start_s: float = 0.0,
    dur_s: float = 360.124,
) -> dict[str, Any]:
    """Build continuous multi-season Rolling Program Scroll spec across the full 6-minute Shodoritu cycle."""
    resolved_score = (
        Path(score_path)
        if score_path is not None
        else (Path(__file__).resolve().parents[1] / "scores" / "shodoritu_6min.json")
    )
    roman_notes = {roman: SHODORITU_SECTION_NOTES[skey] for roman, skey in _SHODORITU_ROMAN_TO_KEY.items()}
    return build_scroll_spec(
        resolved_score,
        start_s=float(start_s),
        dur_s=float(dur_s),
        total_score_dur_s=360.124,
        custom_notes=roman_notes,
    )


def build_shodoritu_12min_scroll_spec(
    score_path: str | Path | None = None,
    cycle_dur_s: float = 360.124,
) -> dict[str, Any]:
    """Build seamless 12-minute (720.248s) Rolling Program Scroll spec: Cycle I + Cycle II (Eternal Return)."""
    c1 = build_shodoritu_full_scroll_spec(score_path=score_path, start_s=0.0, dur_s=cycle_dur_s)
    total_dur = float(cycle_dur_s) * 2.0

    sections: list[dict[str, Any]] = [dict(s) for s in c1.get("sections", [])]
    for sec in c1.get("sections", []):
        s2 = dict(sec)
        s2["rel_start_s"] = float(sec["rel_start_s"]) + float(cycle_dur_s)
        s2["rel_end_s"] = float(sec["rel_end_s"]) + float(cycle_dur_s)
        s2["scroll"] = f"Cycle II — Eternal Return:  {sec['scroll']}"
        s2["guide"] = f"Cycle II (Eternal Return)  •  {sec['guide']}"
        sections.append(s2)

    ensembles: list[dict[str, Any]] = [dict(e) for e in c1.get("ensembles", [])]
    for eb in c1.get("ensembles", []):
        e2 = dict(eb)
        e2["rel_start_s"] = float(eb["rel_start_s"]) + float(cycle_dur_s)
        e2["rel_end_s"] = float(eb["rel_end_s"]) + float(cycle_dur_s)
        ensembles.append(e2)

    return {
        "title": f"{c1.get('title', 'Shodoritu')} — 12-Minute 4K Master",
        "start_s": 0.0,
        "dur_s": total_dur,
        "total_score_dur_s": total_dur,
        "sections": sections,
        "ensembles": ensembles,
    }


def generate_scroll_frame_png(out_png: str | Path, width: int = 1920, height: int = 1080) -> Path:
    """Render a gilded classical turned-brass Rolling Scroll overlay PNG (transparent outside banner)."""
    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path = out_path.with_suffix(".svg")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" viewBox="0 0 1920 1080">
  <defs>
    <linearGradient id="vellumGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b101d" stop-opacity="0.90"/>
      <stop offset="50%" stop-color="#070a13" stop-opacity="0.86"/>
      <stop offset="100%" stop-color="#0d1220" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="goldBar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#8b6b2b"/>
      <stop offset="22%" stop-color="#ebd086"/>
      <stop offset="50%" stop-color="#fff0bc"/>
      <stop offset="78%" stop-color="#e2be6c"/>
      <stop offset="100%" stop-color="#8b6b2b"/>
    </linearGradient>
    <linearGradient id="rollerBody" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#4e3711"/>
      <stop offset="28%" stop-color="#d4ad59"/>
      <stop offset="48%" stop-color="#fff2c2"/>
      <stop offset="74%" stop-color="#b48939"/>
      <stop offset="100%" stop-color="#3c290b"/>
    </linearGradient>
    <linearGradient id="curlShadowL" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000000" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="curlShadowR" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000000" stop-opacity="0.0"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0.55"/>
    </linearGradient>
  </defs>

  <!-- Soft outer drop halo beneath banner -->
  <rect x="74" y="933" width="1772" height="126" rx="4" fill="#000000" fill-opacity="0.42"/>

  <!-- Dark obsidian-vellum unfurled scroll body -->
  <rect x="76" y="936" width="1768" height="118" fill="url(#vellumGrad)"/>

  <!-- Inner scroll edge curl depth shadows -->
  <rect x="76" y="936" width="28" height="118" fill="url(#curlShadowL)"/>
  <rect x="1816" y="936" width="28" height="118" fill="url(#curlShadowR)"/>

  <!-- Top & bottom double brushed-gold frame rails -->
  <rect x="76" y="936" width="1768" height="2.6" fill="url(#goldBar)"/>
  <rect x="76" y="942" width="1768" height="1.0" fill="#b48d44" fill-opacity="0.55"/>
  <rect x="76" y="1051.4" width="1768" height="2.6" fill="url(#goldBar)"/>
  <rect x="76" y="1047" width="1768" height="1.0" fill="#b48d44" fill-opacity="0.55"/>

  <!-- Background track for real-time progress needle along top inner rail -->
  <rect x="84" y="939.5" width="1752" height="2.2" fill="#e6c478" fill-opacity="0.18"/>

  <!-- Left & right vertical architectural dividers separating Crest | Rolling Notes | Timecode -->
  <line x1="508" y1="948" x2="508" y2="1042" stroke="#d9b466" stroke-opacity="0.55" stroke-width="1.5"/>
  <polygon points="508,991 513,996 508,1001 503,996" fill="#ebd086"/>

  <line x1="1718" y1="948" x2="1718" y2="1042" stroke="#d9b466" stroke-opacity="0.55" stroke-width="1.5"/>
  <polygon points="1718,991 1723,996 1718,1001 1713,996" fill="#ebd086"/>

  <!-- Left Turned Brushed-Gold Scroll Roller + Knurled Finials -->
  <rect x="52" y="929" width="24" height="132" rx="6" fill="url(#rollerBody)" stroke="#f6dc99" stroke-opacity="0.55" stroke-width="1"/>
  <rect x="49" y="922" width="30" height="8" rx="3" fill="url(#rollerBody)"/>
  <circle cx="64" cy="918" r="5" fill="#ebd086"/>
  <rect x="49" y="1060" width="30" height="8" rx="3" fill="url(#rollerBody)"/>
  <circle cx="64" cy="1072" r="5" fill="#ebd086"/>

  <!-- Right Turned Brushed-Gold Scroll Roller + Knurled Finials -->
  <rect x="1844" y="929" width="24" height="132" rx="6" fill="url(#rollerBody)" stroke="#f6dc99" stroke-opacity="0.55" stroke-width="1"/>
  <rect x="1841" y="922" width="30" height="8" rx="3" fill="url(#rollerBody)"/>
  <circle cx="1856" cy="918" r="5" fill="#ebd086"/>
  <rect x="1841" y="1060" width="30" height="8" rx="3" fill="url(#rollerBody)"/>
  <circle cx="1856" cy="1072" r="5" fill="#ebd086"/>
</svg>'''

    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(
        [RSVG_BIN, "-w", str(width), "-h", str(height), str(svg_path), "-o", str(out_path)],
        check=True,
    )
    svg_path.unlink(missing_ok=True)
    return out_path


def write_scroll_ass(
    scroll_spec: dict[str, Any],
    out_ass: str | Path,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Write synchronized ASS script for section crest, telemetry, rolling program notes & progress bar."""
    out_path = Path(out_ass)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Crest,DejaVu Serif,22,&H008DD5F4,&H008DD5F4,&H80060810,&H00000000,1,0,0,0,100,100,0,0,1,1.2,0.5,4,0,0,0,1
Style: Telemetry,Noto Sans,17,&H00F2DFCE,&H00F2DFCE,&H80060810,&H00000000,0,0,0,0,100,100,0.3,0,1,1.0,0,4,0,0,0,1
Style: Voices,Noto Sans,15,&H00D8B49A,&H00D8B49A,&H80060810,&H00000000,0,0,0,0,100,100,0.2,0,1,1.0,0,4,0,0,0,1
Style: RollingText,DejaVu Serif,24,&H00ECF6FA,&H00ECF6FA,&H9005070E,&H00000000,0,0,0,0,100,100,0,0,1,1.4,0.6,4,0,0,0,1
Style: StageGuide,Noto Sans,16,&H0084BED8,&H0084BED8,&H80060810,&H00000000,0,1,0,0,100,100,0.2,0,1,1.0,0,4,0,0,0,1
Style: Timecode,Noto Sans,22,&H008DD5F4,&H008DD5F4,&H80060810,&H00000000,1,0,0,0,100,100,0.6,0,1,1.0,0,5,0,0,0,1
Style: TimeTotal,Noto Sans,14,&H00D8B49A,&H00D8B49A,&H80060810,&H00000000,0,0,0,0,100,100,0.4,0,1,1.0,0,5,0,0,0,1
Style: ProgBar,Noto Sans,10,&H0078C8F2,&H0078C8F2,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines: list[str] = [header.rstrip("\n")]
    dur_s = float(scroll_spec["dur_s"])
    start_s = float(scroll_spec["start_s"])
    total_dur_s = max(1.0, float(scroll_spec["total_score_dur_s"]))

    def _ev(layer: int, t0: float, t1: float, style: str, text: str) -> str:
        return f"Dialogue: {layer},{_fmt_ass_ts(t0)},{_fmt_ass_ts(t1)},{style},,0,0,0,,{text}"

    # 1) Left Section Crest, Telemetry & Contextual Stage Guide + Center Rolling Text
    scroll_speed = 92.0  # px/sec
    clip_x0, clip_x1 = 524, 1702
    for idx, sec in enumerate(scroll_spec.get("sections", [])):
        t0 = max(0.0, float(sec["rel_start_s"]))
        t1 = min(dur_s, float(sec["rel_end_s"]))
        if t1 - t0 <= 0.05:
            continue
        fade_in = 0 if idx == 0 else 280
        fade_out = 0 if t1 >= dur_s - 0.05 else 280

        crest = _clean_ass_text(str(sec["crest"]))
        telem = _clean_ass_text(str(sec["telemetry"]))
        guide = _clean_ass_text(str(sec["guide"]))
        scroll_body = _clean_ass_text(str(sec["scroll"]))

        lines.append(_ev(2, t0, t1, "Crest", f"{{\\pos(92,964)\\clip(88,944,498,988)\\fad({fade_in},{fade_out})}}{crest}"))
        lines.append(_ev(2, t0, t1, "Telemetry", f"{{\\pos(92,997)\\clip(88,982,498,1016)\\fad({fade_in},{fade_out})}}{telem}"))
        lines.append(_ev(2, t0, t1, "StageGuide", f"{{\\pos({clip_x0},1026)\\clip({clip_x0},1008,{clip_x1},1048)\\fad({fade_in},{fade_out})}}{guide}"))

        # Rolling scroll text spans across full banner cleanly without overlapping subsequent passes
        scroll_text = f"{scroll_body}    •"
        seg_dur = t1 - t0
        unit_w = max(900.0, len(scroll_text) * 15.2 + 120.0)
        x_entry = 580.0 if idx == 0 else 840.0
        # Add continuous non-overlapping rolling cycles across long segments so the scroll never empties
        cycle_offset = 0.0
        first_pass = True
        while t0 + cycle_offset < t1 - 0.1:
            sub_t0 = t0 + cycle_offset
            x0_cur = x_entry if first_pass else clip_x1 + 20.0
            pass_dur = min(seg_dur - cycle_offset, (x0_cur + unit_w - clip_x0 + 60.0) / scroll_speed)
            sub_t1 = min(t1, sub_t0 + max(0.5, pass_dur))
            actual_dx = (sub_t1 - sub_t0) * scroll_speed
            x1_cur = x0_cur - actual_dx
            fin = 150 if first_pass and idx == 0 else 240
            fout = 220 if sub_t1 < dur_s - 0.05 else 0
            lines.append(
                _ev(
                    3,
                    sub_t0,
                    sub_t1,
                    "RollingText",
                    f"{{\\clip({clip_x0},944,{clip_x1},1006)\\move({x0_cur:.1f},975,{x1_cur:.1f},975)\\fad({fin},{fout})}}{scroll_text}",
                )
            )
            # Launch next pass only after this pass's right edge clears clip_x1 - 120px
            next_delay = max(4.0, (x0_cur + unit_w - (clip_x1 - 120.0)) / scroll_speed)
            if sub_t0 + next_delay >= t1 - 1.5:
                break
            cycle_offset += next_delay
            first_pass = False

    # 2) Live Active Ensembles Readout (bottom left)
    for eb in scroll_spec.get("ensembles", []):
        t0 = max(0.0, float(eb["rel_start_s"]))
        t1 = min(dur_s, float(eb["rel_end_s"]))
        if t1 - t0 <= 0.05:
            continue
        lbl = _clean_ass_text(str(eb["label"]))
        lines.append(_ev(2, t0, t1, "Voices", f"{{\\pos(92,1028)\\clip(92,1012,502,1048)}}{lbl}"))

    # 3) Right Symphony Timecode + Animated Top Progress Bar Needle
    total_str = _fmt_mmss(total_dur_s)
    lines.append(_ev(2, 0.0, dur_s, "TimeTotal", f"{{\\pos(1778,1013)}}/ {total_str}"))

    bar_x0, bar_y, bar_w, bar_h = 84.0, 939.5, 1752.0, 2.5
    sec_i = 0
    while float(sec_i) < dur_s - 0.01:
        t0 = float(sec_i)
        t1 = min(dur_s, float(sec_i + 1))
        abs_now = start_s + t0
        lines.append(_ev(2, t0, t1, "Timecode", f"{{\\pos(1778,979)}}{_fmt_mmss(abs_now)}"))

        frac = max(0.002, min(1.0, abs_now / total_dur_s))
        cur_w = max(4, int(round(bar_w * frac)))
        lines.append(
            _ev(
                4,
                t0,
                t1,
                "ProgBar",
                f"{{\\pos({bar_x0:.1f},{bar_y:.1f})\\p1}}m 0 0 l {cur_w} 0 l {cur_w} {bar_h} l 0 {bar_h}{{\\p0}}",
            )
        )
        sec_i += 1

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def burn_scroll_onto_poster(
    in_frame_jpg: str | Path,
    out_poster_jpg: str | Path,
    scroll_png: str | Path,
    scroll_ass: str | Path,
    poster_rel_s: float,
) -> Path:
    """Composite scroll frame + exact subtitle timestamp onto poster JPEG cleanly."""
    in_path = Path(in_frame_jpg)
    out_path = Path(out_poster_jpg)
    ass_escaped = str(scroll_ass).replace("\\", "/").replace(":", "\\:")
    vf = (
        f"[0:v][1:v]overlay=0:0:format=auto,"
        f"setpts=PTS+{poster_rel_s:.3f}/TB,"
        f"ass='{ass_escaped}',"
        f"scale=in_range=full:out_range=limited[vout]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(in_path),
            "-i",
            str(scroll_png),
            "-filter_complex",
            vf,
            "-map",
            "[vout]",
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(out_path),
        ],
        check=True,
    )
    return out_path


def apply_scroll_to_video(
    in_video: str | Path,
    out_video: str | Path,
    scroll_spec: dict[str, Any],
) -> Path:
    """Composite Rolling Program Scroll directly onto an existing rendered video for quick preview tests."""
    in_path = Path(in_video)
    out_path = Path(out_video)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="scroll_test_") as tmpd:
        tmp_dir = Path(tmpd)
        png_path = generate_scroll_frame_png(tmp_dir / "scroll_frame.png")
        ass_path = write_scroll_ass(scroll_spec, tmp_dir / "scroll.ass")
        ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
        fc = (
            f"[0:v][1:v]overlay=0:0:format=auto,"
            f"ass='{ass_escaped}',"
            f"scale=in_range=full:out_range=limited,format=yuv420p[vout]"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(in_path),
                "-i",
                str(png_path),
                "-filter_complex",
                fc,
                "-map",
                "[vout]",
                "-map",
                "0:a?",
                "-c:v",
                "libx264",
                "-profile:v",
                "high",
                "-level",
                "4.1",
                "-crf",
                "20",
                "-color_range",
                "tv",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                "-c:a",
                "copy",
                str(out_path),
            ],
            check=True,
        )
    return out_path
