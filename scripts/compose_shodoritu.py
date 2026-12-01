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

LOOP_TOTAL_BEATS = 460.0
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
    "slow_strings",
    "string_ensemble",
    "tremolo_strings",
    "flute",
    "english_horn",
    "french_horn",
    "shakuhachi",
    "timpani",
    "dotara",
    "ektara",
    "sitar",
}

WIND_TRACKS = {"bansuri", "flute", "english_horn", "french_horn"}
STRICT_CHORD_TRACKS = {
    "slow_strings",
    "string_ensemble",
    "tremolo_strings",
    "harp",
    "celesta",
    "piano",
    "pizzicato",
    "ektara",
    "french_horn",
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


class ScoreBuilder:
    def __init__(self, tempo_segments: List[Tuple[float, float]]):
        self.tempo = TempoMap(tempo_segments)
        self.grid: List[ChordSpan] = []
        self.tracks: Dict[str, TrackSpec] = {}
        self.sections: List[Dict] = []
        self._init_tracks()

    def _init_tracks(self) -> None:
        specs = [
            TrackSpec("ektara", "Ektara (Gourd Drone & Meend)", "ektara", gain=0.92),
            TrackSpec("dotara", "Dotara (Bengal 4-String Lute)", "dotara", warm_lowpass_hz=5600.0, gain=0.92),
            TrackSpec("sitar", "Sitar (22-Shruti Raga)", "sitar", warm_lowpass_hz=3800.0, gain=0.88),
            TrackSpec("bansuri", "Bansuri (Bamboo Flute)", "shakuhachi", warm_lowpass_hz=4600.0, gain=0.88),
            TrackSpec("flute", "Concert Flute", "flute", warm_lowpass_hz=6800.0, gain=0.86),
            TrackSpec("english_horn", "English Horn", "english_horn", gain=0.88),
            TrackSpec("french_horn", "French Horn", "french_horn", gain=0.78),
            TrackSpec("celesta", "Celesta (Rain & Dew)", "celesta", gain=0.76),
            TrackSpec("harp", "Orchestral Harp (53-EDO)", "harp", gain=0.86),
            TrackSpec("piano", "Concert Grand Piano", "piano", gain=0.84),
            TrackSpec("violin", "Solo Violin", "violin", gain=0.86),
            TrackSpec("viola", "Solo Viola", "viola", gain=0.88),
            TrackSpec("cello", "Solo Cello", "cello", gain=0.92),
            TrackSpec("slow_strings", "Atmospheric Slow Strings", "slow_strings", warm_lowpass_hz=4200.0, gain=0.76),
            TrackSpec("string_ensemble", "String Orchestra", "string_ensemble", warm_lowpass_hz=5200.0, gain=0.82),
            TrackSpec("tremolo_strings", "Tremolo Strings", "tremolo_strings", warm_lowpass_hz=4400.0, gain=0.68),
            TrackSpec("pizzicato", "Pizzicato Strings", "pizzicato", gain=0.82),
            TrackSpec("timpani", "Distant Thunder Timpani", "timpani", gain=0.62),
        ]
        for s in specs:
            self.tracks[s.id] = s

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

        return {
            "title": "Shodoritu (ষড়ঋতু) — Six Seasons of Bangladesh in 53-EDO",
            "description": (
                "An atmospheric, seamlessly loopable ~6-minute (360s) 53-EDO symphonic poem sweeping across the "
                "six seasons of Bangladesh — Grishmo (Summer Bhairav dusk & Kalboishakhi gust), Borsha (Monsoon "
                "Megh Malhar raindrops & longing), Shorot (Autumn Yaman river glow), Hemonto (Harvest Khamaj Baul "
                "warmth), Sheet (Winter Bhairavi fog solitude), and Boshonto (Spring Basant petal bloom returning "
                "seamlessly into Summer's opening Sa drone)."
            ),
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


# =============================================================================
# Full 6-Season Shodoritu Composition (460.0 beats -> ~360.0 seconds)
# =============================================================================
def compose_shodoritu() -> Tuple[ScoreBuilder, Dict]:
    # Smooth, natural tempo map starting & ending at exact 68.0 BPM for seamless loop
    tempo_segments = [
        (0.0, 68.0),    # I. Grishmo opening stillness
        (16.0, 68.0),
        (40.0, 78.0),   # Kalboishakhi rising wind
        (58.0, 76.0),
        (76.0, 72.0),   # II. Borsha arrival
        (100.0, 84.0),  # Monsoon surge
        (132.0, 82.0),
        (156.0, 76.0),  # III. Shorot clearing
        (184.0, 84.0),  # Golden autumn sky
        (220.0, 82.0),
        (236.0, 80.0),  # IV. Hemonto harvest glow
        (264.0, 94.0),  # Folk pulse warmth
        (304.0, 90.0),
        (324.0, 82.0),  # V. Sheet dusk descending
        (340.0, 58.0),  # Winter river mist stillness
        (368.0, 58.0),
        (384.0, 64.0),  # VI. Boshonto dawn stirring
        (416.0, 92.0),  # Spring bloom peak
        (440.0, 76.0),
        (452.0, 68.0),  # Return seamlessly to 68.0 BPM home pulse
        (460.0, 68.0),
    ]
    sb = ScoreBuilder(tempo_segments)

    # =========================================================================
    # I. GRISHMO (গ্রীষ্ম — Summer, Beats 0.0 .. 76.0, Bhairav Twilight k=0)
    # =========================================================================
    sb.add_section(0.0, "I. Grishmo (গ্রীষ্ম) — Summer Dusk & Kalboishakhi")
    sb.add_span(0.0, 24.0, C, "open5", "I.Grishmo_SaDrone", pedal_pc=G)
    sb.add_span(24.0, 40.0, C, "bhairav", "I.Grishmo_Bhairav_C", pedal_pc=C)
    sb.add_span(40.0, 56.0, AB, "maj", "I.Grishmo_Kalboishakhi_Ab", pedal_pc=C)
    sb.add_span(56.0, 76.0, C, "sus2", "I.Grishmo_CalmDusk", pedal_pc=G)

    # Seamless loop-matched opening & pad evolution
    _add_ambient_pad(sb, 0.0, 24.0, [pitch(C, 3), pitch(G, 3), pitch(C, 4)], 0.34, swell="cresc")
    _add_ambient_pad(sb, 24.0, 40.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.42, swell="arch")
    _add_ambient_pad(sb, 40.0, 56.0, [pitch(AB, 2), pitch(C, 3), pitch(EB, 4)], 0.46, swell="arch")
    _add_ambient_pad(sb, 56.0, 76.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.38, swell="dim")

    _add_ektara_breath(sb, 0.0, 76.0, vel=0.40, step_len=4.0)

    # Opening Bansuri & Sitar dialogue in Raga Bhairav (Db=5 Komal Re, E=17, Ab=36, B=48)
    sb.phrase("bansuri", [
        (4.0, 5.5, pitch(E, 4), 0.56),
        (10.0, 3.2, pitch(DB, 4), 0.50),
        (13.5, 6.0, pitch(C, 4), 0.46),
        (24.5, 3.5, pitch(G, 4), 0.62),
        (28.5, 4.0, pitch(AB, 4), 0.66),
        (33.0, 5.0, pitch(E, 4), 0.58),
    ], vibrato=0.35)
    sb.phrase("sitar", [
        (16.0, 1.8, pitch(C, 4), 0.62),
        (18.0, 1.6, pitch(E, 4), 0.66),
        (20.0, 2.5, pitch(F, 4), 0.64),
        (22.5, 3.5, pitch(G, 4), 0.68),
        (36.0, 1.2, pitch(AB, 4), 0.68),
        (37.4, 1.2, pitch(G, 4), 0.64),
        (38.8, 2.2, pitch(E, 4), 0.60),
    ])

    # Kalboishakhi storm gust (Beats 40..56): tremolo shimmer, distant thunder, harp gusts
    for b_st in range(40, 56, 4):
        sb.chord("tremolo_strings", float(b_st), 3.8, [pitch(C, 4), pitch(EB, 4), pitch(AB, 4)], 0.48, swell="arch")
        sb.note("timpani", float(b_st), 1.6, pitch(C, 2), 0.46)
    sb.phrase("cello", [
        (40.5, 4.5, pitch(AB, 3), 0.68),
        (45.5, 3.5, pitch(G, 3), 0.64),
        (49.5, 5.5, pitch(EB, 3), 0.62),
        (56.5, 6.0, pitch(D, 3), 0.54),
        (63.0, 8.0, pitch(C, 3), 0.48),
    ], vibrato=0.30)
    sb.phrase("harp", [
        (56.0, 3.0, pitch(C, 4), 0.52),
        (57.5, 3.0, pitch(D, 4), 0.50),
        (59.0, 4.0, pitch(G, 4), 0.52),
        (64.0, 3.0, pitch(C, 4), 0.48),
        (65.5, 3.0, pitch(G, 4), 0.48),
        (67.0, 5.0, pitch(D, 5), 0.44),
    ])

    # =========================================================================
    # II. BORSHA (বর্ষা — Monsoon, Beats 76.0 .. 156.0, Megh Malhar k=0 -> -1 -> 0)
    # =========================================================================
    sb.add_section(76.0, "II. Borsha (বর্ষা) — Monsoon Megh Malhar & Longing")
    sb.add_span(76.0, 96.0, C, "sus4_7", "II.Borsha_Megh_C", pedal_pc=C)
    sb.add_span(96.0, 116.0, F, "min9", "II.Borsha_Longing_Fm9", pedal_pc=C)
    sb.add_span(116.0, 136.0, AB - 1, "maj7", "II.Borsha_CommaDrop_Ab", pedal_pc=C - 1)
    sb.add_span(136.0, 156.0, C, "minadd9", "II.Borsha_RainClearing_Cm9", pedal_pc=G)

    _add_ambient_pad(sb, 76.0, 96.0, [pitch(C, 3), pitch(G, 3), pitch(F, 4)], 0.46, swell="arch")
    _add_ambient_pad(sb, 96.0, 116.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.54, swell="arch")
    _add_ambient_pad(sb, 116.0, 136.0, [pitch(AB, 2, -1), pitch(EB, 3, -1), pitch(G, 4, -1)], 0.50, swell="arch")
    _add_ambient_pad(sb, 136.0, 156.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.44, swell="dim")

    _add_rain_celesta_harp(sb, 76.0, 116.0, [pitch(G, 5), pitch(F, 5), pitch(C, 5), pitch(BB, 5), pitch(D, 5)], vel=0.48, density=0.75)
    _add_rain_celesta_harp(sb, 116.0, 136.0, [pitch(G, 5, -1), pitch(EB, 5, -1), pitch(C, 5, -1), pitch(G, 5, -1)], vel=0.40, density=1.0)
    _add_rain_celesta_harp(sb, 136.0, 148.0, [pitch(G, 5), pitch(EB, 5), pitch(C, 5), pitch(D, 5)], vel=0.38, density=1.0)

    # Emotional singing Cello & Viola Monsoon aria
    sb.phrase("cello", [
        (78.0, 4.5, pitch(G, 3), 0.72),
        (83.0, 3.5, pitch(F, 3), 0.68),
        (87.0, 5.5, pitch(D, 3), 0.64),
        (96.5, 4.5, pitch(C, 4), 0.76),
        (101.5, 4.0, pitch(AB, 3), 0.74),
        (106.0, 5.0, pitch(G, 3), 0.70),
        (117.0, 5.5, pitch(EB, 4, -1), 0.74),
        (123.0, 5.0, pitch(C, 4, -1), 0.68),
        (129.0, 5.0, pitch(G, 3, -1), 0.62),
    ], vibrato=0.40)
    sb.phrase("sitar", [
        (98.0, 2.0, pitch(F, 4), 0.68),
        (100.2, 2.0, pitch(G, 4), 0.70),
        (102.5, 2.5, pitch(AB, 4), 0.72),
        (105.5, 3.0, pitch(C, 5), 0.74),
        (109.0, 4.0, pitch(G, 4), 0.66),
        (137.0, 2.5, pitch(D, 4), 0.62),
        (140.0, 3.5, pitch(EB, 4), 0.60),
        (144.0, 6.0, pitch(C, 4), 0.52),
    ])
    sb.phrase("bansuri", [
        (84.0, 4.0, pitch(F, 4), 0.62),
        (88.5, 5.0, pitch(BB, 4), 0.66),
        (120.0, 6.0, pitch(G, 4, -1), 0.62),
        (146.0, 7.0, pitch(G, 4), 0.56),
    ], vibrato=0.35)
    # Rolling soft monsoon thunder in distance
    for bt in (80.0, 96.0, 112.0, 128.0):
        st_t = pitch(C, 2, -1) if 116.0 <= bt < 136.0 else pitch(C, 2)
        sb.note("timpani", bt, 2.4, st_t, 0.44)
    sb.chord("string_ensemble", 96.0, 19.0, [pitch(F, 3), pitch(C, 4), pitch(AB, 4)], 0.54, swell="arch")
    sb.chord("string_ensemble", 116.0, 19.0, [pitch(AB, 3, -1), pitch(EB, 4, -1), pitch(C, 5, -1)], 0.50, swell="dim")

    # =========================================================================
    # III. SHOROT (শরৎ — Autumn, Beats 156.0 .. 236.0, Yaman/Kalyan k=0 -> +1)
    # =========================================================================
    sb.add_section(156.0, "III. Shorot (শরৎ) — Clear Autumn Skies & Bhatiali")
    sb.add_span(156.0, 180.0, C, "maj9", "III.Shorot_Yaman_Cmaj9", pedal_pc=G)
    sb.add_span(180.0, 200.0, D + 1, "maj", "III.Shorot_Luminous_D_k+1", pedal_pc=A + 1)
    sb.add_span(200.0, 218.0, G + 1, "maj9", "III.Shorot_SkyRadiance_Gmaj9", pedal_pc=G + 1)
    sb.add_span(218.0, 236.0, C, "add9", "III.Shorot_CalmGlow", pedal_pc=C)

    sb.pedal("piano", 156.0, 78.0)
    _add_ambient_pad(sb, 156.0, 180.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.42, swell="cresc")
    _add_ambient_pad(sb, 180.0, 200.0, [pitch(D, 3, +1), pitch(A, 3, +1), pitch(FS, 4, +1)], 0.48, swell="arch")
    _add_ambient_pad(sb, 200.0, 218.0, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.44, swell="dim")
    _add_ambient_pad(sb, 218.0, 236.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.42, swell="dim")

    # Bhatiali floating Dotara river rhythm (tracks ChordSpan + k shifts dynamically!)
    _add_dotara_sway(sb, 158.0, 234.0, vel=0.48, pattern="bhatiali")

    # Crisp Autumn Piano & Harp open maj9 ripples
    for bp in range(156, 232, 8):
        sp_cur = _span_at(sb, float(bp))
        sb.chord("piano", float(bp), 7.2, sp_cur.voicing(3), 0.46, roll=0.16)
        sb.chord("harp", float(bp) + 2.0, 5.2, sp_cur.voicing(4), 0.48, roll=0.22)
        if 180 <= bp < 218:
            sb.note("celesta", float(bp) + 4.5, 2.5, sp_cur.snap(pitch(B, 5, +1)), 0.42)

    # Radiant Flute & Solo Violin soaring melody (Yaman with Tivra Ma FS=26!)
    sb.phrase("flute", [
        (160.0, 3.0, pitch(E, 5), 0.64),
        (163.5, 2.0, pitch(FS, 5), 0.68),
        (166.0, 4.0, pitch(G, 5), 0.70),
        (170.5, 3.5, pitch(B, 4), 0.62),
        (174.5, 4.5, pitch(D, 5), 0.58),
        (202.0, 3.5, pitch(A, 5, +2), 0.72),
        (206.0, 3.0, pitch(G, 5, +1), 0.68),
        (209.5, 5.5, pitch(FS, 5, +1), 0.64),
    ], vibrato=0.30)
    sb.phrase("violin", [
        (182.0, 4.0, pitch(FS, 5, +1), 0.72),
        (186.5, 3.5, pitch(A, 5, +1), 0.76),
        (190.5, 5.5, pitch(D, 5, +1), 0.68),
        (218.5, 5.0, pitch(E, 5), 0.64),
        (224.0, 6.0, pitch(G, 5), 0.60),
    ], vibrato=0.38)

    # =========================================================================
    # IV. HEMONTO (হেমন্ত — Harvest, Beats 236.0 .. 324.0, Khamaj & 7:4 Warmth k=+1 -> 0)
    # =========================================================================
    sb.add_section(236.0, "IV. Hemonto (হেমন্ত) — Harvest Gold & Baul Spirit")
    sb.add_span(236.0, 260.0, C + 1, "dom7", "IV.Hemonto_Baul_C7_k+1", pedal_pc=C + 1)
    sb.add_span(260.0, 284.0, F, "maj", "IV.Hemonto_Harvest_F", pedal_pc=C)
    sb.add_span(284.0, 304.0, G, "sus4", "IV.Hemonto_Dusk_Gsus4", pedal_pc=D)
    sb.add_span(304.0, 324.0, C, "add9", "IV.Hemonto_Returning_C", pedal_pc=G)

    _add_ambient_pad(sb, 236.0, 260.0, [pitch(C, 3, +1), pitch(G, 3, +1), pitch(E, 4, +1)], 0.44, swell="arch")
    _add_ambient_pad(sb, 260.0, 284.0, [pitch(F, 3), pitch(C, 4), pitch(A, 4)], 0.50, swell="arch")
    _add_ambient_pad(sb, 284.0, 304.0, [pitch(G, 3), pitch(C, 4), pitch(D, 4)], 0.44, swell="arch")
    _add_ambient_pad(sb, 304.0, 324.0, [pitch(C, 3), pitch(G, 3), pitch(D, 4)], 0.40, swell="dim")

    _add_ektara_breath(sb, 236.0, 324.0, vel=0.52, step_len=2.0)
    _add_dotara_sway(sb, 236.0, 316.0, vel=0.58, pattern="harvest")

    # Gentle earthy harvest pizzicato pulse
    for bp in range(240, 312, 2):
        sp_p = _span_at(sb, float(bp))
        p_note = sp_p.bass_root(3) if hasattr(sp_p, "bass_root") else (sp_p.voicing(3)[0] if bp % 4 == 0 else sp_p.voicing(3)[1])
        sb.note("pizzicato", float(bp), 0.7, p_note, 0.46)

    # Golden French Horn twilight glow & nostalgic English Horn folk song
    sb.chord("french_horn", 260.0, 11.0, [pitch(F, 3), pitch(C, 4), pitch(A, 4)], 0.52, swell="arch")
    sb.chord("french_horn", 284.0, 12.0, [pitch(G, 3), pitch(D, 4), pitch(C, 5)], 0.46, swell="dim")

    sb.phrase("english_horn", [
        (240.0, 3.0, pitch(E, 4, +1), 0.68),
        (243.5, 2.5, pitch(BB_HARM, 4, +1), 0.72),
        (246.5, 3.5, pitch(A, 4, +1), 0.70),
        (250.5, 4.5, pitch(G, 4, +1), 0.66),
        (264.0, 3.5, pitch(A, 4), 0.74),
        (268.0, 3.0, pitch(G, 4), 0.68),
        (271.5, 4.5, pitch(F, 4), 0.64),
        (290.0, 5.0, pitch(D, 4), 0.62),
        (296.0, 6.0, pitch(C, 4), 0.56),
    ], vibrato=0.35)
    sb.phrase("viola", [
        (276.0, 4.0, pitch(C, 4), 0.66),
        (280.5, 3.5, pitch(A, 3), 0.64),
        (305.0, 5.0, pitch(E, 4), 0.60),
        (311.0, 6.0, pitch(G, 3), 0.52),
    ], vibrato=0.30)

    # =========================================================================
    # V. SHEET (শীত — Winter, Beats 324.0 .. 384.0, Bhairavi Mist k=0 -> -1)
    # =========================================================================
    sb.add_section(324.0, "V. Sheet (শীত) — Winter Mist & Frost Dew")
    sb.add_span(324.0, 348.0, C, "min", "V.Sheet_Mist_Cm", pedal_pc=C)
    sb.add_span(348.0, 368.0, AB - 1, "maj7", "V.Sheet_Bhairavi_Ab_k-1", pedal_pc=C - 1)
    sb.add_span(368.0, 384.0, C, "open5", "V.Sheet_DawnHush", pedal_pc=G)

    _add_ambient_pad(sb, 324.0, 348.0, [pitch(C, 3), pitch(G, 3), pitch(EB, 4)], 0.38, swell="dim")
    _add_ambient_pad(sb, 348.0, 368.0, [pitch(AB, 2, -1), pitch(EB, 3, -1), pitch(C, 4, -1)], 0.36, swell="arch")
    _add_ambient_pad(sb, 368.0, 384.0, [pitch(C, 3), pitch(G, 3), pitch(C, 4)], 0.34, swell="cresc")

    # Sparse crystalline frost dew sparkles on Celesta & Harp
    for bw in range(326, 382, 4):
        st_top = pitch(G, 5) if bw < 348 else (pitch(EB, 5, -1) if bw < 368 else pitch(G, 5))
        sb.note("celesta", float(bw), 2.4, st_top, 0.38)
        sb.note("harp", float(bw) + 1.5, 3.2, st_top - OCT, 0.40)

    # Intimate lonely winter dialogue: Cello -> English Horn -> Bansuri
    sb.phrase("cello", [
        (328.0, 6.0, pitch(EB, 3), 0.62),
        (335.0, 5.5, pitch(DB, 3), 0.56),
        (341.0, 6.0, pitch(C, 3), 0.52),
    ], vibrato=0.34)
    sb.phrase("english_horn", [
        (348.5, 5.0, pitch(C, 4, -1), 0.58),
        (354.5, 4.5, pitch(EB, 4, -1), 0.60),
        (360.0, 6.0, pitch(AB, 3, -1), 0.54),
    ], vibrato=0.32)
    sb.phrase("bansuri", [
        (368.0, 5.0, pitch(G, 4), 0.54),
        (373.5, 4.5, pitch(DB, 4), 0.48),
        (378.5, 5.0, pitch(C, 4), 0.44),
    ], vibrato=0.30)

    # =========================================================================
    # VI. BOSHONTO (বসন্ত — Spring, Beats 384.0 .. 460.0, Basant Bloom -> Sa Loop k=0)
    # =========================================================================
    sb.add_section(384.0, "VI. Boshonto (বসন্ত) — Spring Bloom & Eternal Return")
    sb.add_span(384.0, 404.0, C, "add9", "VI.Boshonto_Dawn_Cadd9", pedal_pc=G)
    sb.add_span(404.0, 424.0, G + 1, "maj9", "VI.Boshonto_Bloom_G_k+1", pedal_pc=G + 1)
    sb.add_span(424.0, 444.0, C + 1, "maj_sharp4", "VI.Boshonto_BasantPeak_C", pedal_pc=G + 1)
    sb.add_span(444.0, 460.0, C, "open5", "VI.Boshonto_HomeSa_k=0", pedal_pc=G)

    _add_ambient_pad(sb, 384.0, 404.0, [pitch(C, 3), pitch(G, 3), pitch(E, 4)], 0.44, swell="cresc")
    _add_ambient_pad(sb, 404.0, 444.0, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.56, swell="arch")
    # CRITICAL LOOP SEAM: ends smoothly on exact opening C3-G3-C4 open fifth chord with swell="dim" bridging back to 0.0!
    _add_ambient_pad(sb, 444.0, 460.0, [pitch(C, 3), pitch(G, 3), pitch(C, 4)], 0.36, swell="dim")

    _add_ektara_breath(sb, 440.0, 460.0, vel=0.40, step_len=4.0)
    _add_dotara_sway(sb, 392.0, 444.0, vel=0.52, pattern="harvest")

    sb.pedal("piano", 384.0, 68.0)
    for bp in range(392, 444, 8):
        sp_cur = _span_at(sb, float(bp))
        sb.chord("piano", float(bp), 7.2, sp_cur.voicing(3), 0.50, roll=0.14)
        sb.chord("harp", float(bp) + 1.0, 6.0, sp_cur.voicing(4), 0.52, roll=0.18)

    sb.chord("string_ensemble", 408.0, 15.8, [pitch(G, 3, +1), pitch(D, 4, +1), pitch(B, 4, +1)], 0.54, swell="arch")
    sb.chord("string_ensemble", 424.0, 16.0, [pitch(C, 4, +1), pitch(G, 4, +1), pitch(E, 5, +1)], 0.54, swell="dim")

    # Joyous Basant Raga dialogue across Sitar, Flute, Violin & Piano settling back into Sa(C)
    sb.phrase("sitar", [
        (392.0, 2.0, pitch(E, 4), 0.64),
        (394.2, 1.8, pitch(F, 4), 0.66),
        (396.2, 2.2, pitch(FS, 4), 0.70),
        (398.5, 3.0, pitch(A, 4), 0.72),
        (402.0, 2.0, pitch(G, 4), 0.68),
        (425.0, 2.2, pitch(E, 4, +1), 0.70),
        (427.5, 2.2, pitch(FS, 4, +1), 0.72),
        (430.0, 3.0, pitch(G, 4, +1), 0.74),
        (434.0, 4.0, pitch(C, 5, +1), 0.66),
    ])
    sb.phrase("flute", [
        (406.0, 3.0, pitch(B, 4, +1), 0.68),
        (409.5, 3.0, pitch(D, 5, +1), 0.72),
        (413.0, 4.5, pitch(G, 5, +1), 0.74),
        (432.0, 4.0, pitch(E, 5, +1), 0.64),
        (437.0, 5.5, pitch(C, 5, +1), 0.56),
    ], vibrato=0.30)
    sb.phrase("violin", [
        (410.0, 4.0, pitch(E, 5, +1), 0.72),
        (414.5, 4.0, pitch(G, 5, +1), 0.76),
        (419.0, 5.5, pitch(B, 5, +1), 0.72),
        (444.0, 6.0, pitch(G, 4), 0.48),
        (451.0, 8.0, pitch(C, 4), 0.36),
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


def fold_wav_circular_loop(raw_wav: Path, out_wav: Path, loop_seconds: float) -> None:
    """Fold trailing reverb tail [loop_seconds .. end] onto [0 .. tail] for a seamless infinite loop."""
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

    # Gentle boundary cross-smoothing across +/-128 samples (~2.7ms) at seam to eliminate any sub-sample jump
    seam_n = min(128, loop_frames // 8)
    for k in range(seam_n):
        w = 0.5 * (1.0 - math.cos(math.pi * k / float(seam_n)))
        end_idx = (loop_frames - seam_n + k) * nch
        start_idx = k * nch
        for c in range(2):
            avg = 0.5 * (out_f[end_idx + c] + out_f[start_idx + c])
            out_f[end_idx + c] = w * avg + (1.0 - w) * out_f[end_idx + c]
            out_f[start_idx + c] = (1.0 - w) * avg + w * out_f[start_idx + c]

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


def main() -> None:
    parser = argparse.ArgumentParser(description="Compose & circular-fold Shodoritu 6-season 53-EDO score.")
    parser.add_argument("--fold-loop", nargs=2, metavar=("RAW_WAV", "OUT_WAV"), help="Fold reverb tail cleanly for infinite loop")
    args = parser.parse_args()

    sb, score = compose_shodoritu()
    t_loop = validate_score(sb, score)

    if args.fold_loop:
        fold_wav_circular_loop(Path(args.fold_loop[0]), Path(args.fold_loop[1]), t_loop)
        return

    repo_root = Path(__file__).resolve().parents[1]
    out_path = repo_root / "scores" / "shodoritu_6min.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(score, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
