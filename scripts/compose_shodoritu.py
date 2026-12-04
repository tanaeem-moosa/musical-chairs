#!/usr/bin/env python3
"""Compose 'Shodoritu (ষড়ঋতু) — Six Seasons of Bangladesh in 53-EDO'.

A ~6-minute (360s) atmospheric, seamlessly loopable hybrid Bengal-folk + chamber-orchestral
symphonic poem expressing the emotional arc of the six seasons of Bangladesh in pure 53-EDO shrutis:
  I.   Grishmo (গ্রীষ্ম — Summer): Dusk heat shimmer & brief Kalboishakhi storm (Bhairav/Marwa, k=0)
  II.  Borsha (বর্ষা — Monsoon): Deep clouds, raindrop sparkles & romantic longing (Megh Malhar, k=0 -> -1 -> 0)
  III. Shorot (শরৎ — Autumn): Luminous river skies & Bhatiali float (Yaman/Kalyan, k=0 -> +1)
  IV.  Hemonto (হেমন্ত — Late Autumn): Golden harvest earthiness & Baul glow (Khamaj/7:4, k=+1 -> 0)
  V.   Sheet (শীত — Winter): Fog-bound dawn solitude & frost droplets (Darbari/Bhairavi, k=0 -> -1)
  VI.  Boshonto (বসন্ত — Spring): Blooming petals & joyous dawn returning seamlessly into Grishmo (Basant, k=-1 -> +1 -> 0)

Also provides `--fold-loop <raw.wav> <loop.wav>` to circularly fold trailing reverb onto the
opening so continuous playback loops forever with zero cut or silence.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# =============================================================================
# 53-EDO Pitch & Tuning Constants (C4 = 0, OCT = 53, A4 = 39 = 440.0 Hz)
# =============================================================================
OCT = 53
SEMI = 5        # 16:15 (113.21c) — Komal Re / Ni shimmer
DIESIS = 2      # 128:125 (~45.28c)
COMMA = 1       # 81:80 (~22.64c) — Syntonic comma
M2 = 9          # 9:8 (203.77c) — Shuddha Re
m2_MINOR = 8    # 10:9 (181.13c)
m3 = 14         # 6:5 (316.98c) — Komal Ga
M3 = 17         # 5:4 (384.91c) — Shuddha Ga
P4 = 22         # 4:3 (498.11c) — Shuddha Ma
TIVRA_MA = 26   # 45:32 / pure M3 above D(9): 9+17=26 — Tivra Ma
P5 = 31         # 3:2 (701.89c) — Pa
m6 = 36         # 8:5 (815.09c) — Komal Dha
M6 = 39         # 5:3 (883.02c) — Shuddha Dha
HARM_7 = 43     # 7:4 (973.58c) — Septimal 7th
PYTH_m7 = 44    # 16:9 (996.23c) — Komal Ni (Darbari/Megh)
JUST_m7 = 45    # 9:5 (1018.87c) — Komal Ni (5-limit)
M7 = 48         # 15:8 (1086.79c) — Shuddha Ni

C = 0
DB = 5          # Komal Re
D_MINUS = 8
D = 9           # Shuddha Re
EB = 14         # Komal Ga
E = 17          # Shuddha Ga
F = 22          # Shuddha Ma
FS = 26         # Tivra Ma
G = 31          # Pa
AB = 36         # Komal Dha
A = 39          # Shuddha Dha
BB_HARM = 43    # 7:4 Bb
BB = 44         # Komal Ni (Megh/Darbari)
BB_JUST = 45    # 9:5 Bb
B = 48          # Shuddha Ni

LOOP_TOTAL_BEATS = 476.0
LOOP_EDGE_BPM = 68.0


def pitch(pc: int, octave: int, k: int = 0) -> int:
    """Exact 53-EDO step centered at C4=0 shifted by syntonic comma offset `k`."""
    return pc + (octave - 4) * OCT + k


CHORD_TEMPLATES: Dict[str, Tuple[int, ...]] = {
    "open5": (0, P5),
    "maj": (0, M3, P5),
    "min": (0, m3, P5),
    "add9": (0, M3, P5, M2),
    "minadd9": (0, m3, P5, M2),
    "maj7": (0, M3, P5, M7),
    "maj9": (0, M3, P5, M7, M2),
    "min7": (0, m3, P5, JUST_m7),
    "min9": (0, m3, P5, JUST_m7, M2),
    "dom7": (0, M3, P5, HARM_7),
    "dom9": (0, M3, P5, HARM_7, M2),
    "sus2": (0, M2, P5),
    "sus4": (0, P4, P5),
    "sus4_7": (0, P4, P5, PYTH_m7),
    "maj_sharp4": (0, M3, P5, TIVRA_MA),
    "bhairav": (0, M3, P5),
}

# Modal extensions allowed in singing melodic voices (never trigger false clashes on raga ornaments)
MELODY_EXTRA: Dict[str, Tuple[int, ...]] = {
    "open5": (SEMI, M2, m3, M3, P4, TIVRA_MA, m6, M6, PYTH_m7, M7),
    "maj": (SEMI, M2, P4, TIVRA_MA, m6, M6, PYTH_m7, M7),
    "min": (SEMI, M2, P4, m6, M6, PYTH_m7, JUST_m7),
    "add9": (P4, TIVRA_MA, M6, M7),
    "minadd9": (P4, m6, PYTH_m7, JUST_m7),
    "maj7": (M2, P4, TIVRA_MA, M6),
    "maj9": (P4, TIVRA_MA, M6),
    "min7": (M2, P4, m6, PYTH_m7),
    "min9": (P4, m6, PYTH_m7),
    "dom7": (M2, P4, M6, PYTH_m7),
    "dom9": (P4, M6, PYTH_m7),
    "sus2": (m3, M3, P4, m6, M6, PYTH_m7, JUST_m7, M7),
    "sus4": (M2, m3, M3, m6, M6, PYTH_m7, JUST_m7),
    "sus4_7": (M2, m3, M6, m6, JUST_m7),
    "maj_sharp4": (M2, M6, M7),
    "bhairav": (SEMI, P4, m6, M7),
}

ALLOWED_INSTRUMENTS = {
    "piano",
    "harp",
    "celesta",
    "pizzicato",
    "violin",
    "viola",
    "cello",
    "contrabass",
    "slow_strings",
    "string_ensemble",
    "tremolo_strings",
    "flute",
    "clarinet",
    "english_horn",
    "french_horn",
    "trombone",
    "shakuhachi",
    "timpani",
    "dotara",
    "ektara",
    "sitar",
}

WIND_TRACKS = {"bansuri", "flute", "english_horn", "french_horn", "trombone"}
STRICT_CHORD_TRACKS = {
    "slow_strings",
    "string_ensemble",
    "tremolo_strings",
    "contrabass",
    "harp",
    "celesta",
    "piano",
    "pizzicato",
    "ektara",
    "french_horn",
    "trombone",
    "timpani",
}


@dataclass
class ChordSpan:
    start: float
    end: float
    root_pc: int
    quality: str
    label: str = ""
    pedal_pc: Optional[int] = None

    @property
    def chord_pcs(self) -> Set[int]:
        ivs = CHORD_TEMPLATES[self.quality]
        pcs = {(self.root_pc + iv) % OCT for iv in ivs}
        if self.pedal_pc is not None:
            pcs.add(self.pedal_pc % OCT)
        return pcs

    @property
    def melody_pcs(self) -> Set[int]:
        pcs = set(self.chord_pcs)
        for iv in MELODY_EXTRA.get(self.quality, ()):
            pcs.add((self.root_pc + iv) % OCT)
        return pcs

    def snap(self, target_step: int) -> int:
        pcs = self.chord_pcs
        best = target_step
        best_dist = 999
        for d in range(-26, 27):
            cand = target_step + d
            if cand % OCT in pcs and abs(d) < best_dist:
                best_dist = abs(d)
                best = cand
        return best

    def voicing(self, base_oct: int = 3, include_9: bool = True) -> List[int]:
        r = self.root_pc + (base_oct - 4) * OCT
        while r < (base_oct - 4) * OCT - 10:
            r += OCT
        while r > (base_oct - 3) * OCT - 10:
            r -= OCT
        q = self.quality
        if q == "open5":
            return [r, r + P5, r + OCT]
        if q == "maj":
            return [r, r + P5, r + OCT + M3]
        if q == "min":
            return [r, r + P5, r + OCT + m3]
        if q == "add9":
            return [r, r + P5, r + OCT + M2, r + OCT + M3] if include_9 else [r, r + P5, r + OCT + M3]
        if q == "minadd9":
            return [r, r + P5, r + OCT + M2, r + OCT + m3] if include_9 else [r, r + P5, r + OCT + m3]
        if q == "maj7":
            return [r, r + P5, r + M7, r + OCT + M3]
        if q == "maj9":
            return [r, r + P5, r + M7, r + OCT + M2, r + OCT + M3] if include_9 else [r, r + P5, r + M7, r + OCT + M3]
        if q == "min7":
            return [r, r + P5, r + JUST_m7, r + OCT + m3]
        if q == "min9":
            return [r, r + P5, r + JUST_m7, r + OCT + M2, r + OCT + m3] if include_9 else [r, r + P5, r + JUST_m7, r + OCT + m3]
        if q == "dom7":
            return [r, r + P5, r + HARM_7, r + OCT + M3]
        if q == "dom9":
            return [r, r + P5, r + HARM_7, r + OCT + M2, r + OCT + M3] if include_9 else [r, r + P5, r + HARM_7, r + OCT + M3]
        if q == "sus2":
            return [r, r + P5, r + OCT + M2]
        if q == "sus4":
            return [r, r + P5, r + OCT + P4]
        if q == "sus4_7":
            return [r, r + P5, r + PYTH_m7, r + OCT + P4]
        if q == "maj_sharp4":
            return [r, r + P5, r + OCT + TIVRA_MA, r + OCT + M3]
        return [r, r + M3, r + P5]


class TempoMap:
    """Analytical tempo integration matching Rust src/score.rs."""

    def __init__(self, segments: List[Tuple[float, float]]):
        self.segments = sorted(segments, key=lambda x: x[0])

    def beat_to_seconds(self, beat: float) -> float:
        if len(self.segments) == 1:
            return beat * (60.0 / self.segments[0][1])
        secs = 0.0
        first_b, first_bpm = self.segments[0]
        if beat <= first_b:
            return beat * (60.0 / first_bpm)
        if first_b > 0.0:
            secs += first_b * (60.0 / first_bpm)

        for i in range(len(self.segments) - 1):
            a_b, a_bpm = self.segments[i]
            b_b, b_bpm = self.segments[i + 1]
            if beat <= a_b:
                break
            end_b = min(beat, b_b)
            span = b_b - a_b
            partial = end_b - a_b
            if partial <= 0.0:
                continue
            if span <= 1e-9 or abs(b_bpm - a_bpm) < 1e-6:
                secs += partial * (60.0 / a_bpm)
            else:
                slope = (b_bpm - a_bpm) / span
                bpm_end = a_bpm + slope * partial
                secs += (60.0 / slope) * math.log(bpm_end / a_bpm)
            if beat <= b_b:
                return secs

        last_b, last_bpm = self.segments[-1]
        if beat > last_b:
            secs += (beat - last_b) * (60.0 / last_bpm)
        return secs

    def to_json(self) -> List[Dict[str, float]]:
        return [{"beat": round(b, 4), "bpm": round(bpm, 3)} for b, bpm in self.segments]


@dataclass
class TrackSpec:
    id: str
    name: str
    instrument: str
    warm_lowpass_hz: Optional[float] = None
    gain: float = 1.0
    notes: List[Dict] = field(default_factory=list)
    pedals: List[Dict[str, float]] = field(default_factory=list)


VARIATIONS: Dict[str, Dict] = {
    "var1_warm_shakuhachi": {
        "stem": "shodoritu_var1_warm_shakuhachi",
        "title": "Shodoritu Var 1: Warm Shakuhachi — 2600 Hz LP + Rub Fixes",
        "description": (
            "Audition Variation 1: Keeps the shakuhachi bansuri rolled down cleanly to 2600 Hz LP, "
            "adds 2400 Hz LP on English Horn and 2200 Hz LP on Ektara, and fixes the 0:27 & 4:51 rubs "
            "plus Hemonto ~3:03 woodwind/ektara balance."
        ),
        "tracks": {
            "bansuri": {"instrument": "shakuhachi", "warm_lowpass_hz": 2600.0, "gain": 0.80, "name": "Bansuri (Warm Shakuhachi LP)"},
            "english_horn": {"instrument": "english_horn", "warm_lowpass_hz": 2400.0, "gain": 0.76, "name": "English Horn (2400 Hz Warm LP)"},
            "ektara": {"warm_lowpass_hz": 2200.0, "gain": 0.80, "name": "Ektara (Warm Gourd LP)"},
        },
    },
    "var2_velvet_flute": {
        "stem": "shodoritu_var2_velvet_flute",
        "title": "Shodoritu Var 2: Velvet Flute — Soft Low-Passed Flute (Zero Reed Edge)",
        "description": (
            "Audition Variation 2: Swaps the breathy shakuhachi bansuri for a velvety low-passed Concert "
            "Flute (2400 Hz LP) for zero breathy edge, paired with 2400 Hz LP English Horn, 2200 Hz LP "
            "Ektara, and all 0:27 / 3:03 / 4:51 harmonic smoothness fixes."
        ),
        "tracks": {
            "bansuri": {"instrument": "flute", "warm_lowpass_hz": 2400.0, "gain": 0.82, "name": "Bansuri (Velvet Flute LP)"},
            "english_horn": {"instrument": "english_horn", "warm_lowpass_hz": 2400.0, "gain": 0.76, "name": "English Horn (2400 Hz Warm LP)"},
            "ektara": {"warm_lowpass_hz": 2200.0, "gain": 0.80, "name": "Ektara (Warm Gourd LP)"},
        },
    },
    "var3_clarinet_wood": {
        "stem": "shodoritu_var3_clarinet_wood",
        "title": "Shodoritu Var 3: Woody Clarinet — Hollow Clarinet Bansuri (2000 Hz LP)",
        "description": (
            "Audition Variation 3: Voices the bansuri line on a warm chalumeau/hollow Clarinet (2000 Hz LP) "
            "with darker 2200 Hz LP English Horn, 2000 Hz LP Ektara, and all 0:27 / 3:03 / 4:51 rub fixes."
        ),
        "tracks": {
            "bansuri": {"instrument": "clarinet", "warm_lowpass_hz": 2000.0, "gain": 0.78, "name": "Bansuri (Woody Clarinet LP)"},
            "english_horn": {"instrument": "english_horn", "warm_lowpass_hz": 2200.0, "gain": 0.74, "name": "English Horn (2200 Hz Dark LP)"},
            "ektara": {"warm_lowpass_hz": 2000.0, "gain": 0.78, "name": "Ektara (Dark Gourd LP)"},
        },
    },
    "var4_silky_chamber": {
        "stem": "shodoritu_var4_silky_chamber",
        "title": "Shodoritu Var 4: Ultra-Smooth — Soft Flute + Alto Viola (Zero Reeds)",
        "description": (
            "Audition Variation 4: Completely eliminates every breathy or double-reed nasal edge by "
            "playing Bansuri on a soft 2200 Hz LP Flute and replacing English Horn in Hemonto & Sheet with "
            "a singing 2600 Hz LP Alto Viola, alongside 1800 Hz LP Ektara and all 0:27 / 3:03 / 4:51 fixes."
        ),
        "tracks": {
            "bansuri": {"instrument": "flute", "warm_lowpass_hz": 2200.0, "gain": 0.80, "name": "Bansuri (Silky Flute LP)"},
            "english_horn": {"instrument": "viola", "warm_lowpass_hz": 2600.0, "gain": 0.86, "name": "Alto Viola (Replaces English Horn)"},
            "ektara": {"warm_lowpass_hz": 1800.0, "gain": 0.76, "name": "Ektara (Ultra-Warm LP)"},
        },
    },
}


class ScoreBuilder:
    def __init__(self, tempo_segments: List[Tuple[float, float]], variant: Optional[str] = None):
        self.tempo = TempoMap(tempo_segments)
        self.variant = variant
        self.grid: List[ChordSpan] = []
        self.tracks: Dict[str, TrackSpec] = {}
        self.sections: List[Dict] = []
        self._init_tracks()

    def _init_tracks(self) -> None:
        specs = [
            TrackSpec("ektara", "Ektara (Gourd Drone & Meend)", "ektara", gain=0.92),
            TrackSpec("dotara", "Dotara (Bengal 4-String Lute)", "dotara", warm_lowpass_hz=5600.0, gain=0.92),
            TrackSpec("sitar", "Sitar (22-Shruti Raga)", "sitar", warm_lowpass_hz=3800.0, gain=0.88),
            TrackSpec("bansuri", "Bansuri (Bamboo Flute)", "shakuhachi", warm_lowpass_hz=3600.0, gain=0.86),
            TrackSpec("flute", "Concert Flute", "flute", warm_lowpass_hz=6800.0, gain=0.86),
            TrackSpec("english_horn", "English Horn", "english_horn", gain=0.88),
            TrackSpec("french_horn", "French Horn", "french_horn", gain=0.78),
            TrackSpec("trombone", "Warm Brass Swells", "trombone", warm_lowpass_hz=2600.0, gain=0.68),
            TrackSpec("celesta", "Celesta (Rain & Dew)", "celesta", gain=0.76),
            TrackSpec("harp", "Orchestral Harp (53-EDO)", "harp", gain=0.86),
            TrackSpec("piano", "Concert Grand Piano", "piano", gain=0.84),
            TrackSpec("violin", "Solo Violin", "violin", gain=0.86),
            TrackSpec("viola", "Solo Viola", "viola", gain=0.88),
            TrackSpec("cello", "Solo Cello", "cello", gain=0.92),
            TrackSpec("contrabass", "Contrabass (Storm & Monsoon Depth)", "contrabass", gain=0.84),
            TrackSpec("slow_strings", "Atmospheric Slow Strings", "slow_strings", warm_lowpass_hz=4200.0, gain=0.76),
            TrackSpec("string_ensemble", "String Orchestra", "string_ensemble", warm_lowpass_hz=5200.0, gain=0.82),
            TrackSpec("tremolo_strings", "Tremolo Strings", "tremolo_strings", warm_lowpass_hz=4400.0, gain=0.68),
            TrackSpec("pizzicato", "Pizzicato Strings", "pizzicato", gain=0.82),
            TrackSpec("timpani", "Distant Thunder Timpani", "timpani", gain=0.62),
        ]
        for s in specs:
            self.tracks[s.id] = s
        if self.variant:
            v_cfg = VARIATIONS[self.variant]
            for tid, overrides in v_cfg.get("tracks", {}).items():
                if tid in self.tracks:
                    ts = self.tracks[tid]
                    if "instrument" in overrides:
                        ts.instrument = overrides["instrument"]
                    if "warm_lowpass_hz" in overrides:
                        ts.warm_lowpass_hz = overrides["warm_lowpass_hz"]
                    if "gain" in overrides:
                        ts.gain = overrides["gain"]
                    if "name" in overrides:
                        ts.name = overrides["name"]

    def add_section(self, beat: float, title: str) -> None:
        self.sections.append({"beat": round(beat, 3), "title": title})

    def add_span(
        self,
        start: float,
        end: float,
        root_pc: int,
        quality: str,
        label: str = "",
        pedal_pc: Optional[int] = None,
    ) -> ChordSpan:
        span = ChordSpan(
            start=start,
            end=end,
            root_pc=root_pc % OCT,
            quality=quality,
            label=label,
            pedal_pc=(pedal_pc % OCT) if pedal_pc is not None else None,
        )
        self.grid.append(span)
        return span

    def _safe_dur(self, beat: float, dur: float, step: int, strict: bool) -> float:
        end = min(LOOP_TOTAL_BEATS - 0.02, beat + dur)
        pc = step % OCT
        for sp in self.grid:
            if sp.end <= beat + 1e-6:
                continue
            if sp.start >= end - 1e-6:
                break
            if sp.start > beat + 1e-6:
                allowed = sp.chord_pcs if strict else sp.melody_pcs
                if pc not in allowed:
                    end = min(end, sp.start - 0.04)
                    break
        return max(0.08, end - beat)

    def note(
        self,
        track_id: str,
        beat: float,
        dur: float,
        step: int,
        vel: float,
        *,
        meend_cents: float = 0.0,
        swell: Optional[str] = None,
        vibrato: float = 0.0,
        breath_swell: Optional[bool] = None,
        trim_to_chord: bool = True,
    ) -> None:
        if beat >= LOOP_TOTAL_BEATS - 0.05:
            return
        tr = self.tracks[track_id]
        strict = track_id in STRICT_CHORD_TRACKS
        if trim_to_chord:
            dur = self._safe_dur(beat, dur, step, strict=strict)
        else:
            dur = max(0.08, min(dur, LOOP_TOTAL_BEATS - 0.02 - beat))
        if breath_swell is None:
            breath_swell = track_id in WIND_TRACKS
        v = max(0.08, min(0.92, float(vel)))
        entry: Dict = {
            "beat": round(beat, 4),
            "dur": round(dur, 4),
            "step": int(step),
            "vel": round(v, 3),
        }
        if abs(meend_cents) > 1e-3:
            entry["meend_cents"] = round(float(meend_cents), 2)
        if breath_swell:
            entry["breath_swell"] = True
        if swell:
            entry["swell"] = swell
        if vibrato > 0.01:
            entry["vibrato"] = round(float(vibrato), 2)
        tr.notes.append(entry)

    def pedal(self, track_id: str, beat: float, dur: float) -> None:
        if beat >= LOOP_TOTAL_BEATS - 0.1:
            return
        d = min(dur, LOOP_TOTAL_BEATS - 0.05 - beat)
        if d > 0.2:
            self.tracks[track_id].pedals.append({"beat": round(beat, 3), "dur": round(d, 3)})

    def chord(
        self,
        track_id: str,
        beat: float,
        dur: float,
        steps: List[int],
        vel: float,
        *,
        roll: float = 0.0,
        swell: Optional[str] = None,
    ) -> None:
        for i, st in enumerate(steps):
            t = beat + i * roll
            d = max(0.20, dur - i * roll)
            self.note(track_id, t, d, st, vel, swell=swell)

    def phrase(
        self,
        track_id: str,
        notes: List[Tuple[float, float, int, float]],
        *,
        vibrato: float = 0.0,
    ) -> None:
        for b, d, st, v in notes:
            self.note(track_id, b, d, st, v, vibrato=vibrato)

    def build_dict(self) -> Dict:
        tracks_out = []
        for s in self.tracks.values():
            if not s.notes:
                continue
            s.notes.sort(key=lambda x: (x["beat"], x["step"]))
            td: Dict = {
                "id": s.id,
                "name": s.name,
                "instrument": s.instrument,
                "gain": s.gain,
                "notes": s.notes,
            }
            if s.warm_lowpass_hz is not None:
                td["warm_lowpass_hz"] = s.warm_lowpass_hz
            if s.pedals:
                td["pedals"] = sorted(s.pedals, key=lambda x: x["beat"])
            tracks_out.append(td)

        title = "Shodoritu (ষড়ঋতু) — Six Seasons of Bangladesh in 53-EDO"
        description = (
            "An atmospheric, seamlessly loopable ~6-minute (360s) 53-EDO symphonic poem sweeping across the "
            "six seasons of Bangladesh — Grishmo (Summer Bhairav dusk & Kalboishakhi gust), Borsha (Monsoon "
            "Megh Malhar raindrops & longing), Shorot (Autumn Yaman river glow), Hemonto (Harvest Khamaj Baul "
            "warmth), Sheet (Winter Bhairavi fog solitude), and Boshonto (Spring Basant petal bloom returning "
            "seamlessly into Summer's opening Sa drone)."
        )
        if self.variant:
            v_cfg = VARIATIONS[self.variant]
            title = v_cfg["title"]
            description = v_cfg["description"]

        return {
            "title": title,
            "description": description,
            "sample_rate": 48000,
            "tail_seconds": 4.5,
            "reverb_rt60": 2.4,
            "end_silence_seconds": 0.0,
            "tempo": self.tempo.to_json(),
            "sections": self.sections,
            "tracks": tracks_out,
        }


# =============================================================================
# Harmonic & Pattern Helpers
# =============================================================================
def _add_ambient_pad(sb: ScoreBuilder, start: float, end: float, pad_notes: List[int], vel: float, swell: str = "arch") -> None:
    dur = end - start
    if dur <= 0.4:
        return
    for st in pad_notes:
        sb.note("slow_strings", start, dur - 0.08, st, vel, swell=swell)


def _span_at(sb: ScoreBuilder, beat: float) -> ChordSpan:
    for sp in sb.grid:
        if sp.start <= beat + 1e-4 < sp.end:
            return sp
    return sb.grid[-1]


def _add_ektara_breath(sb: ScoreBuilder, start: float, end: float, vel: float = 0.48, step_len: float = 4.0) -> None:
    b = start
    idx = 0
    while b < end - 0.4:
        sp = _span_at(sb, b)
        d = min(step_len * 0.92, end - b - 0.05)
        st_lo = sp.snap(pitch(C, 3))
        st_hi = sp.snap(pitch(G, 3)) if (G % OCT) in sp.chord_pcs else st_lo + OCT
        st = st_lo if idx % 2 == 0 else st_hi
        meend = 18.0 if (idx % 4 == 2) else (-14.0 if idx % 4 == 3 else 0.0)
        v = vel * (0.92 + 0.08 * math.sin(idx * 0.9))
        sb.note("ektara", b, d, st, v, meend_cents=meend, trim_to_chord=True)
        b += step_len
        idx += 1


def _add_dotara_sway(sb: ScoreBuilder, start: float, end: float, vel: float = 0.50, pattern: str = "bhatiali") -> None:
    b = start
    while b < end - 0.5:
        if pattern == "bhatiali":
            offsets = [(0.0, 1.3, 0, vel), (1.5, 0.9, 1, vel * 0.85), (2.5, 1.2, 2, vel * 0.92),
                       (4.0, 1.4, 3, vel * 0.78), (5.5, 1.0, 1, vel * 0.82), (6.75, 0.9, 2, vel * 0.75)]
            step_b = 8.0
        else:
            offsets = [(0.0, 0.9, 0, vel), (1.0, 0.8, 1, vel * 0.82), (2.0, 0.9, 2, vel * 0.94),
                       (3.0, 0.8, 1, vel * 0.80), (4.0, 0.9, 3, vel * 0.86), (5.0, 0.8, 2, vel * 0.88),
                       (6.0, 0.8, 1, vel * 0.84), (7.0, 0.8, 0, vel * 0.76)]
            step_b = 8.0
        for off, d, slot, vv in offsets:
            t_cur = b + off
            if t_cur >= end - 0.2:
                continue
            sp = _span_at(sb, t_cur)
            v3 = sp.voicing(3, include_9=False)
            r = v3[0]
            choices = (r, v3[1] if len(v3) > 1 else r + P5, v3[-1], r + OCT)
            sb.note("dotara", t_cur, min(d, end - t_cur - 0.04), choices[slot], vv)
        b += step_b


def _add_rain_celesta_harp(sb: ScoreBuilder, start: float, end: float, steps: List[int], vel: float = 0.44, density: float = 0.75) -> None:
    b = start
    idx = 0
    while b < end - 0.3:
        sp_c = _span_at(sb, b)
        st = sp_c.snap(steps[idx % len(steps)])
        d = min(1.4, end - b - 0.04)
        sb.note("celesta", b, d, st, vel * (0.85 + 0.15 * ((idx * 3) % 4) / 3.0))
        t_h = b + density * 0.45
        if idx % 2 == 0 and t_h < end - 0.2:
            hst = _span_at(sb, t_h).snap(steps[(idx + 2) % len(steps)] - OCT)
            sb.note("harp", t_h, min(2.0, end - b - 0.1), hst, vel * 0.88)
        b += density
        idx += 1


def _add_kalboishakhi_vortex(sb: ScoreBuilder, start: float, end: float) -> None:
    """Swirling cyclonic wind vortex across strings, flute, and harp for Kalboishakhi."""
    sp_mid = start + 0.45 * (end - start)
    # 1. Swirling multi-octave wind helix (rising & whipping downward gusts)
    cycle_dts = (0.375, 0.375, 0.25, 0.25, 0.375, 0.25)
    contour = (3, 4, 4, 5, 6, 5, 4, 5, 4, 3, 4, 5)
    b = start
    idx = 0
    while b < end - 0.35:
        sp = _span_at(sb, b)
        # Dynamic intensity bell peaking cleanly in the eyewall
        progress = (b - start) / max(1e-6, end - start)
        env = math.sin(math.pi * max(0.05, min(0.95, progress)))
        gust = 0.46 + 0.42 * env

        dt = cycle_dts[idx % len(cycle_dts)] if env > 0.45 else 0.50
        oct_pick = contour[idx % len(contour)]
        voicing = sp.voicing(oct_pick, include_9=True)
        pick = voicing[(idx * 2 + (idx // 3)) % len(voicing)]

        # Alternating harp & bowed whirl gusts
        sb.note("harp", b, min(1.3, end - b - 0.04), sp.snap(pick), 0.34 * gust + 0.14)
        if idx % 2 == 0:
            v_step = sp.snap(pick + (OCT if oct_pick < 5 else 0))
            sb.note("violin", b, min(0.85, end - b - 0.04), v_step, 0.42 * gust + 0.16, vibrato=0.28)
        else:
            va_step = sp.snap(pick - (OCT if oct_pick > 4 else 0))
            sb.note("viola", b, min(0.90, end - b - 0.04), va_step, 0.42 * gust + 0.16, vibrato=0.25)

        if idx % 4 == 2 and b + 0.6 < end - 0.2:
            fl_step = sp.snap(voicing[-1] + (OCT if oct_pick < 5 else 0))
            sb.note("flute", b, min(1.2, end - b - 0.04), fl_step, 0.38 * gust + 0.16, vibrato=0.35)

        # Wind sheet sustain bursts
        if idx % 12 == 0 and b + 3.8 < end:
            tr_voicing = sp.voicing(4, include_9=False)
            sb.chord("tremolo_strings", b, min(3.8, end - b - 0.08), tr_voicing, 0.34 + 0.24 * env, swell="arch")

        # Keep bass anchor sparse on C2 (-106), non-overlapping and >= P4 from timpani G2
        if b >= sp_mid - 4.0 and idx % 8 == 0 and b + 3.5 < end:
            c2_dur = min(2.4, end - b - 0.08)
            sb.note("contrabass", b, c2_dur, pitch(C, 2), 0.54 + 0.20 * env, swell="arch")

        b += dt
        idx += 1


def _add_monsoon_rain_curtain(sb: ScoreBuilder, start: float, end: float) -> None:
    """Three-layer organic rain shower: scatter patter, cascading downpour sheets, silver mist."""
    rain_steps = (0.3125, 0.25, 0.4375, 0.375, 0.25, 0.50, 0.28125, 0.375)
    pitches_hi = (G, F, C, D, EB, AB, BB)
    b = start
    idx = 0
    while b < end - 0.25:
        sp = _span_at(sb, b)
        frac = (b - start) / max(1e-6, end - start)
        # Density & velocity curve: gentle onset -> heavy middle downpour -> soft drip-out
        storm_curve = 0.55 + 0.45 * math.sin(math.pi * min(0.96, max(0.08, frac * 0.92 + 0.08)))
        if frac > 0.78:
            storm_curve *= max(0.35, 1.0 - (frac - 0.78) * 2.4)

        dt = rain_steps[idx % len(rain_steps)]
        if frac > 0.78:
            dt *= 1.55

        # Layer 1: High celesta & muted pizzicato raindrops (non-metronomic prime offsets)
        pc_pick = pitches_hi[(idx * 5 + 1) % len(pitches_hi)]
        oct_c = 5 if (idx % 3 != 0) else 6
        c_step = sp.snap(pitch(pc_pick, oct_c))
        c_vel = (0.24 + 0.22 * ((idx * 7) % 5) / 4.0) * storm_curve
        sb.note("celesta", b, min(0.95, end - b - 0.04), c_step, max(0.18, c_vel))

        if idx % 2 == 1 and b + 0.14 < end - 0.2:
            tp = b + 0.12
            sp_p = _span_at(sb, tp)
            p_step = sp_p.snap(pitch(pitches_hi[(idx * 3 + 2) % len(pitches_hi)], 4 if idx % 4 == 1 else 5))
            sb.note("pizzicato", tp, min(0.55, end - tp - 0.04), p_step, max(0.20, 0.34 * storm_curve))

        # Layer 2: Cascading 3-note downward rain-sheet ripples on Harp & light high Piano
        if idx % 5 == 0 and b + 1.2 < end - 0.2 and frac < 0.86:
            cascade_pcs = (G, F, D, C)
            for j, c_pc in enumerate(cascade_pcs[:3]):
                tj = b + j * 0.16
                if tj < end - 0.12:
                    sp_j = _span_at(sb, tj)
                    sb.note("harp", tj, min(1.8, end - tj - 0.05), sp_j.snap(pitch(c_pc, 5)), 0.34 * storm_curve)
            if idx % 10 == 0:
                tpia = b + 0.08
                sb.note("piano", tpia, min(1.4, end - tpia - 0.05), _span_at(sb, tpia).snap(pitch(G, 6)), 0.28 * storm_curve)

        # Layer 3: Subtle high shimmer mist during heaviest rain
        if 0.22 < frac < 0.75 and idx % 16 == 0 and b + 6.0 < end:
            sb.chord(
                "tremolo_strings",
                b,
                min(5.8, end - b - 0.08),
                [sp.snap(pitch(C, 5)), sp.snap(pitch(G, 5))],
                0.24 * storm_curve,
                swell="arch",
            )

        b += dt
        idx += 1


# =============================================================================
# Full 6-Season Shodoritu Composition (476.0 beats -> ~360.0 seconds)
# =============================================================================
def compose_shodoritu(variant: Optional[str] = None) -> Tuple[ScoreBuilder, Dict]:
    smooth = variant is not None
    # Smooth, natural tempo map starting & ending at exact 68.0 BPM for seamless loop
    tempo_segments = [
        (0.0, 68.0),    # I. Grishmo warm twilight stillness
        (16.0, 68.0),
        (24.0, 66.0),   # Barometric drop
        (36.0, 74.0),   # Thunderheads roll in
        (52.0, 118.0),  # Kalboishakhi nor'wester tornado eyewall surge
        (68.0, 114.0),  # Tornado vortex spinning out
        (80.0, 80.0),   # Cool squall-line clearing
        (92.0, 74.0),   # II. Borsha arrival
        (114.0, 88.0),  # Heavy monsoon downpour
        (146.0, 88.0),
        (172.0, 76.0),  # III. Shorot clearing
        (200.0, 84.0),  # Golden autumn sky
        (236.0, 82.0),
        (252.0, 80.0),  # IV. Hemonto harvest glow
        (280.0, 94.0),  # Folk pulse warmth
        (320.0, 90.0),
        (340.0, 82.0),  # V. Sheet dusk descending
        (356.0, 58.0),  # Winter river mist stillness
        (384.0, 58.0),
        (400.0, 64.0),  # VI. Boshonto dawn stirring
        (432.0, 92.0),  # Spring bloom peak
        (456.0, 76.0),
        (468.0, 68.0),  # Return seamlessly to 68.0 BPM home pulse
        (476.0, 68.0),
    ]
    sb = ScoreBuilder(tempo_segments, variant=variant)

    # =========================================================================
    # I. GRISHMO (গ্রীষ্ম — Summer, Beats 0.0 .. 92.0, Bhairav Dusk -> Kalboishakhi Tornado)
    # =========================================================================
    sb.add_section(0.0, "I. Grishmo (গ্রীষ্ম) — Summer Dusk & Kalboishakhi Tornado")
    if smooth:
        sb.add_section(24.0, "★ Check 1: Pre-Storm (0:27 Rub Fix)")
    sb.add_span(0.0, 24.0, C, "open5", "I.Grishmo_SaDrone", pedal_pc=G)
    sb.add_span(24.0, 36.0, C, "bhairav", "I.Grishmo_BarometricDrop_Bhairav", pedal_pc=C)
    sb.add_span(36.0, 52.0, AB, "maj", "I.Grishmo_KalboishakhiWall_Ab", pedal_pc=C)
    sb.add_span(52.0, 72.0, F, "min9", "I.Grishmo_KalboishakhiVortex_Fm9", pedal_pc=C)
    sb.add_span(72.0, 92.0, C, "sus2", "I.Grishmo_AfterStormCalm", pedal_pc=G)

    # Warm dusk opening (keeps octave 4 open around Bansuri so ~10s has zero minor-second rub!)
    _add_ambient_pad(sb, 0.0, 24.0, [pitch(C, 3), pitch(G, 3)], 0.34, swell="cresc")
    if smooth:
        _add_ambient_pad(sb, 24.0, 36.0, [pitch(C, 3), pitch(G, 3)], 0.36, swell="arch")
    else:
        _add_ambient_pad(sb, 24.0, 36.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.40, swell="arch")
    _add_ambient_pad(sb, 36.0, 52.0, [pitch(AB, 2), pitch(C, 3), pitch(EB, 4)], 0.48, swell="cresc")
    _add_ambient_pad(sb, 52.0, 72.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.50, swell="dim")
    _add_ambient_pad(sb, 72.0, 92.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.38, swell="dim")

    _add_ektara_breath(sb, 0.0, 34.0, vel=0.40, step_len=4.0)
    _add_ektara_breath(sb, 76.0, 92.0, vel=0.38, step_len=4.0)

    # Serene late-afternoon Bansuri & Sitar opening (~10s smooth & luminous, no harsh Db4 over C4)
    bansuri_grishmo_24_36 = (
        [
            (25.0, 3.2, pitch(G, 4), 0.48),
            (28.5, 2.8, pitch(F, 4), 0.46),
            (31.6, 3.4, pitch(E, 4), 0.44),
        ]
        if smooth
        else [
            (25.0, 3.5, pitch(G, 4), 0.56),
            (29.0, 4.0, pitch(AB, 4), 0.58),
        ]
    )
    sb.phrase("bansuri", [
        (3.5, 4.8, pitch(E, 4), 0.48),
        (9.0, 4.2, pitch(G, 4), 0.48),
        (14.0, 5.2, pitch(E, 4), 0.45),
        (19.8, 3.8, pitch(C, 4), 0.42),
        *bansuri_grishmo_24_36,
    ], vibrato=0.32)
    sitar_grishmo_24_36 = (
        [
            (24.5, 2.5, pitch(E, 4), 0.56),
            (27.5, 2.2, pitch(F, 4), 0.52),
            (30.0, 3.0, pitch(E, 4), 0.50),
        ]
        if smooth
        else [
            (24.5, 2.5, pitch(E, 4), 0.62),
            (27.5, 2.2, pitch(DB, 5), 0.56),
            (30.0, 3.0, pitch(C, 5), 0.58),
        ]
    )
    sb.phrase("sitar", [
        (16.0, 1.8, pitch(C, 4), 0.58),
        (18.0, 1.8, pitch(E, 4), 0.62),
        (20.2, 2.2, pitch(G, 4), 0.64),
        *sitar_grishmo_24_36,
        (78.0, 2.5, pitch(G, 4), 0.58),
        (81.0, 3.5, pitch(D, 4), 0.54),
    ])

    # Barometric Drop & Looming Cloud Wall (Beats 24..52)
    sb.note("contrabass", 24.5, 11.0, pitch(C, 2), 0.48, swell="cresc")
    sb.chord("french_horn", 36.0, 15.0, [pitch(AB, 3), pitch(C, 4), pitch(EB, 4)], 0.52, swell="cresc")
    sb.chord("trombone", 44.0, 15.0, [pitch(AB, 3), pitch(C, 4), pitch(EB, 4)], 0.50, swell="cresc")
    sb.chord("string_ensemble", 52.0, 18.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.60, swell="arch")

    # Explosive Kalboishakhi Tornado Vortex + Thunderclaps (Beats 36..72)
    _add_kalboishakhi_vortex(sb, 36.0, 72.0)
    sb.chord("trombone", 52.0, 14.0, [pitch(F, 3), pitch(C, 4), pitch(EB, 4)], 0.56, swell="arch")
    for bt, st_t, vt in (
        (36.0, pitch(AB, 2), 0.44),
        (44.0, pitch(C, 2), 0.54),
        (52.0, pitch(G, 2), 0.66),
        (56.0, pitch(C, 2), 0.62),
        (60.0, pitch(G, 2), 0.68),
        (64.0, pitch(C, 2), 0.62),
        (68.0, pitch(G, 2), 0.52),
    ):
        sb.note("timpani", bt, 2.0, st_t, vt)

    sb.phrase("cello", [
        (42.0, 5.0, pitch(AB, 3), 0.68),
        (47.5, 4.0, pitch(EB, 3), 0.66),
        (52.5, 5.0, pitch(C, 4), 0.72),
        (58.0, 5.0, pitch(AB, 3), 0.70),
        (63.5, 5.5, pitch(G, 3), 0.64),
        (73.0, 6.0, pitch(D, 3), 0.54),
        (80.0, 8.0, pitch(C, 3), 0.48),
    ], vibrato=0.32)
    sb.phrase("harp", [
        (73.0, 3.0, pitch(C, 4), 0.50),
        (74.8, 3.0, pitch(D, 4), 0.48),
        (76.8, 4.0, pitch(G, 4), 0.50),
        (83.0, 3.0, pitch(C, 4), 0.46),
        (84.8, 3.0, pitch(G, 4), 0.46),
        (86.5, 4.5, pitch(D, 5), 0.42),
    ])

    # =========================================================================
    # II. BORSHA (বর্ষা — Monsoon, Beats 92.0 .. 172.0, Megh Malhar k=0 -> -1 -> 0)
    # =========================================================================
    sb.add_section(92.0, "II. Borsha (বর্ষা) — Monsoon Rain & Megh Malhar Longing")
    sb.add_span(92.0, 112.0, C, "sus4_7", "II.Borsha_Megh_C", pedal_pc=C)
    sb.add_span(112.0, 132.0, F, "min9", "II.Borsha_Longing_Fm9", pedal_pc=C)
    sb.add_span(132.0, 152.0, AB - 1, "maj7", "II.Borsha_CommaDrop_Ab", pedal_pc=C - 1)
    sb.add_span(152.0, 172.0, C, "minadd9", "II.Borsha_RainClearing_Cm9", pedal_pc=G)

    sb.pedal("piano", 94.0, 62.0)
    _add_ambient_pad(sb, 92.0, 112.0, [pitch(C, 3), pitch(G, 3), pitch(F, 4)], 0.44, swell="arch")
    _add_ambient_pad(sb, 112.0, 132.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.52, swell="arch")
    _add_ambient_pad(sb, 132.0, 152.0, [pitch(AB, 2, -1), pitch(EB, 3, -1), pitch(G, 4, -1)], 0.48, swell="arch")
    _add_ambient_pad(sb, 152.0, 172.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.42, swell="dim")

    # Organic three-layer Monsoon rain patter, sheets & mist
    _add_monsoon_rain_curtain(sb, 92.0, 170.0)

    # Emotional singing Cello, Sitar & Bansuri Monsoon aria
    sb.phrase("cello", [
        (94.0, 4.5, pitch(G, 3), 0.72),
        (99.0, 3.5, pitch(F, 3), 0.68),
        (103.0, 5.5, pitch(D, 3), 0.64),
        (112.5, 4.5, pitch(C, 4), 0.76),
        (117.5, 4.0, pitch(AB, 3), 0.74),
        (122.0, 5.0, pitch(G, 3), 0.70),
        (133.0, 5.5, pitch(EB, 4, -1), 0.74),
        (139.0, 5.0, pitch(C, 4, -1), 0.68),
        (145.0, 5.0, pitch(G, 3, -1), 0.62),
    ], vibrato=0.40)
    sb.phrase("sitar", [
        (114.0, 2.0, pitch(F, 4), 0.68),
        (116.2, 2.0, pitch(G, 4), 0.70),
        (118.5, 2.5, pitch(AB, 4), 0.72),
        (121.5, 3.0, pitch(C, 5), 0.74),
        (125.0, 4.0, pitch(G, 4), 0.66),
        (153.0, 2.5, pitch(D, 4), 0.62),
        (156.0, 3.5, pitch(EB, 4), 0.60),
        (160.0, 6.0, pitch(C, 4), 0.52),
    ])
    sb.phrase("bansuri", [
        (100.0, 4.0, pitch(F, 4), 0.62),
        (104.5, 5.0, pitch(BB, 4), 0.66),
        (136.0, 6.0, pitch(G, 4, -1), 0.62),
        (162.0, 7.0, pitch(G, 4), 0.56),
    ], vibrato=0.35)
    # Rolling soft monsoon thunder in distance
    for bt in (96.0, 112.0, 128.0, 144.0):
        st_t = pitch(C, 2, -1) if 132.0 <= bt < 152.0 else pitch(C, 2)
        sb.note("timpani", bt, 2.4, st_t, 0.42)
    sb.chord("string_ensemble", 112.0, 19.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.52, swell="arch")
    sb.chord("string_ensemble", 132.0, 19.0, [pitch(AB, 3, -1), pitch(EB, 4, -1), pitch(C, 5, -1)], 0.48, swell="dim")

    # =========================================================================
    # III. SHOROT (শরৎ — Autumn, Beats 172.0 .. 252.0, Yaman/Kalyan k=0 -> +1)
    # =========================================================================
    sb.add_section(172.0, "III. Shorot (শরৎ) — Clear Autumn Skies & Bhatiali")
    sb.add_span(172.0, 196.0, C, "maj9", "III.Shorot_Yaman_Cmaj9", pedal_pc=G)
    sb.add_span(196.0, 216.0, D + 1, "maj", "III.Shorot_Luminous_D_k+1", pedal_pc=A + 1)
    sb.add_span(216.0, 234.0, G + 1, "maj9", "III.Shorot_SkyRadiance_Gmaj9", pedal_pc=G + 1)
    sb.add_span(234.0, 252.0, C, "add9", "III.Shorot_CalmGlow", pedal_pc=C)

    sb.pedal("piano", 172.0, 78.0)
    _add_ambient_pad(sb, 172.0, 196.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.42, swell="cresc")
    _add_ambient_pad(sb, 196.0, 216.0, [pitch(D, 3, +1), pitch(A, 3, +1), pitch(FS, 4, +1)], 0.48, swell="arch")
    _add_ambient_pad(sb, 216.0, 234.0, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.44, swell="dim")
    _add_ambient_pad(sb, 234.0, 252.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.42, swell="dim")

    _add_dotara_sway(sb, 174.0, 250.0, vel=0.48, pattern="bhatiali")

    for bp in range(172, 248, 8):
        sp_cur = _span_at(sb, float(bp))
        sb.chord("piano", float(bp), 7.2, sp_cur.voicing(3), 0.46, roll=0.16)
        sb.chord("harp", float(bp) + 2.0, 5.2, sp_cur.voicing(4), 0.48, roll=0.22)
        if 196 <= bp < 234:
            sb.note("celesta", float(bp) + 4.5, 2.5, sp_cur.snap(pitch(B, 5, +1)), 0.42)

    sb.phrase("flute", [
        (176.0, 3.0, pitch(E, 5), 0.64),
        (179.5, 2.0, pitch(FS, 5), 0.68),
        (182.0, 4.0, pitch(G, 5), 0.70),
        (186.5, 3.5, pitch(B, 4), 0.62),
        (190.5, 4.5, pitch(D, 5), 0.58),
        (218.0, 3.5, pitch(A, 5, +2), 0.72),
        (222.0, 3.0, pitch(G, 5, +1), 0.68),
        (225.5, 5.5, pitch(FS, 5, +1), 0.64),
    ], vibrato=0.30)
    sb.phrase("violin", [
        (198.0, 4.0, pitch(FS, 5, +1), 0.72),
        (202.5, 3.5, pitch(A, 5, +1), 0.76),
        (206.5, 5.5, pitch(D, 5, +1), 0.68),
        (234.5, 5.0, pitch(E, 5), 0.64),
        (240.0, 6.0, pitch(G, 5), 0.60),
    ], vibrato=0.38)

    # =========================================================================
    # IV. HEMONTO (হেমন্ত — Harvest, Beats 252.0 .. 340.0, Khamaj & 7:4 Warmth k=+1 -> 0)
    # =========================================================================
    sb.add_section(
        252.0,
        "★ Check 2: IV. Hemonto (3:03 Woodwind & Ektara)" if smooth else "IV. Hemonto (হেমন্ত) — Harvest Gold & Baul Spirit",
    )
    sb.add_span(252.0, 276.0, C + 1, "dom7", "IV.Hemonto_Baul_C7_k+1", pedal_pc=C + 1)
    sb.add_span(276.0, 300.0, F, "maj", "IV.Hemonto_Harvest_F", pedal_pc=C)
    sb.add_span(300.0, 320.0, G, "sus4", "IV.Hemonto_Dusk_Gsus4", pedal_pc=D)
    sb.add_span(320.0, 340.0, C, "add9", "IV.Hemonto_Returning_C", pedal_pc=G)

    _add_ambient_pad(sb, 252.0, 276.0, [pitch(C, 3, +1), pitch(G, 3, +1), pitch(E, 4, +1)], 0.44, swell="arch")
    _add_ambient_pad(sb, 276.0, 300.0, [pitch(F, 3), pitch(C, 4), pitch(A, 4)], 0.50, swell="arch")
    _add_ambient_pad(sb, 300.0, 320.0, [pitch(G, 3), pitch(C, 4), pitch(D, 4)], 0.44, swell="arch")
    _add_ambient_pad(sb, 320.0, 340.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.40, swell="dim")

    _add_ektara_breath(sb, 252.0, 340.0, vel=0.40 if smooth else 0.52, step_len=2.0)
    _add_dotara_sway(sb, 252.0, 332.0, vel=0.58, pattern="harvest")

    for bp in range(256, 328, 2):
        sp_p = _span_at(sb, float(bp))
        p_note = sp_p.bass_root(3) if hasattr(sp_p, "bass_root") else (sp_p.voicing(3)[0] if bp % 4 == 0 else sp_p.voicing(3)[1])
        sb.note("pizzicato", float(bp), 0.7, p_note, 0.46)

    sb.chord("french_horn", 276.0, 11.0, [pitch(F, 3), pitch(C, 4), pitch(A, 4)], 0.52, swell="arch")
    sb.chord("french_horn", 300.0, 12.0, [pitch(G, 3), pitch(D, 4), pitch(C, 5)], 0.46, swell="dim")

    eh_scale = 0.80 if smooth else 1.0
    sb.phrase("english_horn", [
        (256.0, 3.0, pitch(E, 4, +1), round(0.68 * eh_scale, 3)),
        (259.5, 2.5, pitch(BB_HARM, 4, +1), round(0.72 * eh_scale, 3)),
        (262.5, 3.5, pitch(A, 4, +1), round(0.70 * eh_scale, 3)),
        (266.5, 4.5, pitch(G, 4, +1), round(0.66 * eh_scale, 3)),
        (280.0, 3.5, pitch(A, 4), round(0.74 * eh_scale, 3)),
        (284.0, 3.0, pitch(G, 4), round(0.68 * eh_scale, 3)),
        (287.5, 4.5, pitch(F, 4), round(0.64 * eh_scale, 3)),
        (306.0, 5.0, pitch(D, 4), round(0.62 * eh_scale, 3)),
        (312.0, 6.0, pitch(C, 4), round(0.56 * eh_scale, 3)),
    ], vibrato=0.35)
    sb.phrase("viola", [
        (292.0, 4.0, pitch(C, 4), 0.66),
        (296.5, 3.5, pitch(A, 3), 0.64),
        (321.0, 5.0, pitch(E, 4), 0.60),
        (327.0, 6.0, pitch(G, 3), 0.52),
    ], vibrato=0.30)

    # =========================================================================
    # V. SHEET (শীত — Winter, Beats 340.0 .. 400.0, Bhairavi Mist k=0 -> -1)
    # =========================================================================
    sb.add_section(340.0, "V. Sheet (শীত) — Winter Mist & Frost Dew")
    sb.add_span(340.0, 364.0, C, "min", "V.Sheet_Mist_Cm", pedal_pc=C)
    sb.add_span(364.0, 384.0, AB - 1, "maj7", "V.Sheet_Bhairavi_Ab_k-1", pedal_pc=C - 1)
    sb.add_span(384.0, 400.0, C, "open5", "V.Sheet_DawnHush", pedal_pc=G)

    if smooth:
        sb.add_section(380.0, "★ Check 3: Sheet Ending (4:51 Bansuri Fix)")
    _add_ambient_pad(sb, 340.0, 364.0, [pitch(C, 3), pitch(G, 3), pitch(EB, 4)], 0.38, swell="dim")
    _add_ambient_pad(sb, 364.0, 384.0, [pitch(AB, 2, -1), pitch(EB, 3, -1), pitch(C, 4, -1)], 0.36, swell="arch")
    _add_ambient_pad(
        sb,
        384.0,
        400.0,
        [pitch(C, 3), pitch(G, 3)] if smooth else [pitch(C, 3), pitch(G, 3), pitch(C, 4)],
        0.34,
        swell="cresc",
    )

    for bw in range(342, 398, 4):
        st_top = pitch(G, 5) if bw < 364 else (pitch(EB, 5, -1) if bw < 384 else pitch(G, 5))
        sb.note("celesta", float(bw), 2.4, st_top, 0.38)
        sb.note("harp", float(bw) + 1.5, 3.2, st_top - OCT, 0.40)

    sb.phrase("cello", [
        (344.0, 6.0, pitch(EB, 3), 0.62),
        (351.0, 5.5, pitch(DB, 3), 0.56),
        (357.0, 6.0, pitch(C, 3), 0.52),
    ], vibrato=0.34)
    sb.phrase("english_horn", [
        (364.5, 5.0, pitch(C, 4, -1), 0.58),
        (370.5, 4.5, pitch(EB, 4, -1), 0.60),
        (376.0, 6.0, pitch(AB, 3, -1), 0.54),
    ], vibrato=0.32)
    sb.phrase(
        "bansuri",
        [
            (384.0, 4.8, pitch(G, 4), 0.48),
            (389.5, 4.5, pitch(D, 4), 0.44),
            (394.5, 5.0, pitch(C, 4), 0.40),
        ]
        if smooth
        else [
            (384.0, 5.0, pitch(G, 4), 0.54),
            (389.5, 4.5, pitch(DB, 4), 0.48),
            (394.5, 5.0, pitch(C, 4), 0.44),
        ],
        vibrato=0.30,
    )

    # =========================================================================
    # VI. BOSHONTO (বসন্ত — Spring, Beats 400.0 .. 476.0, Basant Bloom -> Sa Loop k=0)
    # =========================================================================
    sb.add_section(400.0, "VI. Boshonto (বসন্ত) — Spring Bloom & Eternal Return")
    sb.add_span(400.0, 420.0, C, "add9", "VI.Boshonto_Dawn_Cadd9", pedal_pc=G)
    sb.add_span(420.0, 440.0, G + 1, "maj9", "VI.Boshonto_Bloom_G_k+1", pedal_pc=G + 1)
    sb.add_span(440.0, 460.0, C + 1, "maj_sharp4", "VI.Boshonto_BasantPeak_C", pedal_pc=G + 1)
    sb.add_span(460.0, 476.0, C, "open5", "VI.Boshonto_HomeSa_k=0", pedal_pc=G)

    _add_ambient_pad(sb, 400.0, 420.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.44, swell="cresc")
    _add_ambient_pad(sb, 420.0, 460.0, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.56, swell="arch")
    # CRITICAL LOOP SEAM: ends smoothly converging into exact opening C3-G3 drone!
    _add_ambient_pad(sb, 460.0, 476.0, [pitch(C, 3), pitch(G, 3)], 0.34, swell="dim")

    _add_ektara_breath(sb, 456.0, 476.0, vel=0.40, step_len=4.0)
    _add_dotara_sway(sb, 408.0, 460.0, vel=0.52, pattern="harvest")

    sb.pedal("piano", 400.0, 68.0)
    for bp in range(408, 460, 8):
        sp_cur = _span_at(sb, float(bp))
        sb.chord("piano", float(bp), 7.2, sp_cur.voicing(3), 0.50, roll=0.14)
        sb.chord("harp", float(bp) + 1.0, 6.0, sp_cur.voicing(4), 0.52, roll=0.18)

    sb.chord("string_ensemble", 424.0, 15.8, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.54, swell="arch")
    sb.chord("string_ensemble", 440.0, 16.0, [pitch(C, 4, +1), pitch(G, 4, +1), pitch(E, 5, +1)], 0.54, swell="dim")

    sb.phrase("sitar", [
        (408.0, 2.0, pitch(E, 4), 0.64),
        (410.2, 1.8, pitch(F, 4), 0.66),
        (412.2, 2.2, pitch(FS, 4), 0.70),
        (414.5, 3.0, pitch(A, 4), 0.72),
        (418.0, 2.0, pitch(G, 4), 0.68),
        (441.0, 2.2, pitch(E, 4, +1), 0.70),
        (443.5, 2.2, pitch(FS, 4, +1), 0.72),
        (446.0, 3.0, pitch(G, 4, +1), 0.74),
        (450.0, 4.0, pitch(C, 5, +1), 0.66),
    ])
    sb.phrase("flute", [
        (422.0, 3.0, pitch(B, 4, +1), 0.68),
        (425.5, 3.0, pitch(D, 5, +1), 0.72),
        (429.0, 4.5, pitch(G, 5, +1), 0.74),
        (448.0, 4.0, pitch(E, 5, +1), 0.64),
        (453.0, 5.5, pitch(C, 5, +1), 0.56),
    ], vibrato=0.30)
    sb.phrase("violin", [
        (426.0, 4.0, pitch(E, 5, +1), 0.72),
        (430.5, 4.0, pitch(G, 5, +1), 0.76),
        (435.0, 5.5, pitch(B, 5, +1), 0.72),
        (460.0, 6.0, pitch(G, 4), 0.48),
        (467.0, 8.0, pitch(C, 4), 0.36),
    ], vibrato=0.36)

    score = sb.build_dict()
    return sb, score


def validate_score(sb: ScoreBuilder, score: Dict) -> float:
    errors: List[str] = []
    max_beat = 0.0

    for tr in score["tracks"]:
        inst = tr["instrument"]
        tid = tr["id"]
        if inst not in ALLOWED_INSTRUMENTS:
            errors.append(f"Forbidden instrument '{inst}' in track '{tid}'")

        events = []
        for n in tr["notes"]:
            b0 = n["beat"]
            b1 = b0 + n["dur"]
            max_beat = max(max_beat, b1)
            events.append((b0, 1))
            events.append((b1, -1))
            if tid in WIND_TRACKS and not n.get("breath_swell", False):
                errors.append(f"Wind track '{tid}' note at beat {b0:.2f} missing breath_swell")

            strict = tid in STRICT_CHORD_TRACKS
            pc = n["step"] % OCT
            for sp in sb.grid:
                if sp.end <= b0 + 0.02 or sp.start >= b1 - 0.02:
                    continue
                allowed = sp.chord_pcs if strict else sp.melody_pcs
                if pc not in allowed:
                    errors.append(
                        f"Harmony clash: track={tid} beat={b0:.2f}..{b1:.2f} step={n['step']} (pc={pc}) "
                        f"not in {sp.label} (allowed={sorted(allowed)})"
                    )

        events.sort(key=lambda x: (x[0], x[1]))
        cur, peak = 0, 0
        for _, d in events:
            cur += d
            peak = max(peak, cur)
        if peak > 14:
            errors.append(f"Track '{tid}' exceeds safe polyphony: peak={peak}")

    # No close low-register mud below C3 (-53)
    low_notes: List[Tuple[float, float, int, str]] = []
    for tr in score["tracks"]:
        for n in tr["notes"]:
            if n["step"] < -53:
                low_notes.append((n["beat"], n["beat"] + n["dur"], n["step"], tr["id"]))
    low_notes.sort()
    for i in range(len(low_notes)):
        b0, e0, s0, t0 = low_notes[i]
        for j in range(i + 1, len(low_notes)):
            b1, e1, s1, t1 = low_notes[j]
            if b1 >= e0 - 0.05:
                break
            diff = abs(s1 - s0)
            if 0 < diff < P4:
                errors.append(f"Low mud: {t0}({s0}) vs {t1}({s1}) @ beat {max(b0, b1):.2f}")

    t_loop = sb.tempo.beat_to_seconds(LOOP_TOTAL_BEATS)
    if not (355.0 <= t_loop <= 365.0):
        errors.append(f"Loop duration {t_loop:.2f}s outside [355.0, 365.0]s")
    if abs(sb.tempo.segments[0][1] - LOOP_EDGE_BPM) > 1e-4 or abs(sb.tempo.segments[-1][1] - LOOP_EDGE_BPM) > 1e-4:
        errors.append("Start/End loop BPM mismatch!")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):")
        for e in errors[:25]:
            print("  -", e)
        raise SystemExit(1)

    print("SHODORITU VALIDATION PASSED (0 clashes, 0 low mud, exact circular edge alignment)!")
    print(f"Exact Loop Duration: {t_loop:.3f}s ({int(t_loop // 60)}:{t_loop % 60:05.2f}) | Tracks: {len(score['tracks'])}")
    for sec in sb.sections:
        ts = sb.tempo.beat_to_seconds(sec["beat"])
        print(f"  @ {int(ts // 60)}:{ts % 60:05.2f} (beat {sec['beat']:5.1f}): {sec['title']}")
    return t_loop


def fold_wav_circular_loop(
    raw_wav: Path,
    out_wav: Path,
    loop_seconds: float,
    concat_out_wav: Optional[Path] = None,
    cycles: int = 2,
) -> None:
    """Fold trailing reverb tail [loop_seconds .. end] onto [0 .. tail] and optionally emit N connected cycles."""
    with wave.open(str(raw_wav), "rb") as wf:
        nch = wf.getnchannels()
        sampw = wf.getsampwidth()
        sr = wf.getframerate()
        nframes = wf.getnframes()
        assert sampw == 2 and nch == 2, f"Expected 16-bit stereo WAV, got {nch}ch/{sampw*8}bit"
        raw_bytes = wf.readframes(nframes)

    samples = list(struct.unpack(f"<{nframes * nch}h", raw_bytes))
    loop_frames = min(nframes, max(sr * 10, int(round(loop_seconds * sr))))
    tail_frames = max(0, nframes - loop_frames)

    out_f = [samples[i] / 32768.0 for i in range(loop_frames * nch)]

    # Circularly add reverb tail onto start with 50ms cosine feather at tail end
    fade_n = min(tail_frames, int(0.05 * sr))
    for k in range(tail_frames):
        gain = 1.0
        if k >= tail_frames - fade_n and fade_n > 0:
            u = (tail_frames - k) / float(fade_n)
            gain = 0.5 * (1.0 - math.cos(math.pi * u))
        base_out = k * nch
        base_tail = (loop_frames + k) * nch
        out_f[base_out] += gain * (samples[base_tail] / 32768.0)
        out_f[base_out + 1] += gain * (samples[base_tail + 1] / 32768.0)

    # Symmetrical boundary convergence across +/-128 samples (~2.7ms) at seam for 0-LSB discontinuity
    seam_n = min(128, loop_frames // 8)
    mid = [0.5 * (out_f[(loop_frames - 1) * nch + c] + out_f[c]) for c in range(nch)]
    for k in range(seam_n):
        w = 0.5 * (1.0 + math.cos(math.pi * k / float(seam_n)))
        end_idx = (loop_frames - 1 - k) * nch
        start_idx = k * nch
        for c in range(nch):
            out_f[end_idx + c] = w * mid[c] + (1.0 - w) * out_f[end_idx + c]
            out_f[start_idx + c] = w * mid[c] + (1.0 - w) * out_f[start_idx + c]

    # Peak-safe ceiling at -1.0 dBFS (0.891)
    peak = max(abs(v) for v in out_f)
    scale = min(1.0, 0.891 / peak) if peak > 0.891 else 1.0
    out_i = [max(-32767, min(32767, int(round(v * scale * 32767.0)))) for v in out_f]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(nch)
        wf.setsampwidth(sampw)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(out_i)}h", *out_i))

    seam_delta = max(abs(out_i[0] - out_i[-2]), abs(out_i[1] - out_i[-1]))
    print(
        f"[fold_loop] {raw_wav.name} -> {out_wav.name}: {loop_frames / sr:.3f}s "
        f"(folded {tail_frames / sr:.2f}s tail, scale={scale:.3f}, seam_delta={seam_delta} LSB)"
    )

    if concat_out_wav is not None and cycles >= 2:
        packed_cycle = struct.pack(f"<{len(out_i)}h", *out_i)
        concat_out_wav.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(concat_out_wav), "wb") as wf:
            wf.setnchannels(nch)
            wf.setsampwidth(sampw)
            wf.setframerate(sr)
            for _ in range(cycles):
                wf.writeframes(packed_cycle)
        print(
            f"[concat_loop] {concat_out_wav.name}: {cycles}x cycles = {(cycles * loop_frames) / sr:.3f}s "
            f"(exact circular seam @ {loop_frames / sr:.3f}s, seam_delta={seam_delta} LSB)"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Compose & circular-fold Shodoritu 6-season 53-EDO score.")
    parser.add_argument("--fold-loop", nargs=2, metavar=("RAW_WAV", "OUT_WAV"), help="Fold reverb tail cleanly for infinite loop")
    parser.add_argument("--concat-out", type=Path, default=None, help="Optional connected N-cycle loop WAV output path")
    parser.add_argument("--cycles", type=int, default=2, help="Number of cycles to connect when --concat-out is given")
    parser.add_argument("--emit-variations", action="store_true", help="Compose, validate, and write all 4 timbre/smoothness audition variations")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]

    if args.emit_variations:
        for v_key, v_cfg in VARIATIONS.items():
            sb_v, score_v = compose_shodoritu(variant=v_key)
            validate_score(sb_v, score_v)
            v_path = repo_root / "scores" / f"{v_cfg['stem']}.json"
            v_path.parent.mkdir(parents=True, exist_ok=True)
            v_path.write_text(json.dumps(score_v, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Wrote {v_path} ({v_path.stat().st_size / 1024:.1f} KB)")
        return

    sb, score = compose_shodoritu()
    t_loop = validate_score(sb, score)

    if args.fold_loop:
        fold_wav_circular_loop(
            Path(args.fold_loop[0]),
            Path(args.fold_loop[1]),
            t_loop,
            concat_out_wav=args.concat_out,
            cycles=args.cycles,
        )
        return

    out_path = repo_root / "scores" / "shodoritu_6min.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(score, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
