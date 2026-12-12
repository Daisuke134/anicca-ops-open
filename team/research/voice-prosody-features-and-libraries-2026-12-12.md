# Voice prosody features and open-source libraries

Task: Issue #1905, Data Gap 05, voice and call audio pipe. Date 2026-12-12 JST.
Canonical framing: `docs/company-state/CANONICAL-COMPANY.md` (draft PR #1899). A call is an
intervention in the wild. The conversation Anicca sends is the stimulus, the person's voice is the
response, and we read that response to choose the next stimulus. Raw audio is not the product.

This file names the features the prototype extracts, the open-source libraries that can compute them,
and their licenses. The prototype in `team/scripts/prosody_analyzer.py` uses only numpy (BSD-3),
scipy (BSD-3), stdlib `wave`, and system ffmpeg, so the shipped dependency surface stays permissive.

## 1. Features

All features are computed per utterance from short frames (25 ms window, 10 ms hop). Every feature is

| Group | Feature (JSON field) | What it measures | Why it informs the next stimulus |
|---|---|---|---|
| pitch | `pitch.mean_hz`, `pitch.median_hz` | fundamental frequency F0 | register; a low flat voice reads calm, a high one reads activation |
| pitch | `pitch.std_semitones`, `pitch.range_semitones` | F0 variability in semitones | the main arousal cue; small range reads steady, wide range reads animated or agitated |
| pitch | `pitch.voiced_ratio` | fraction of frames with clear F0 | how much speech is voiced vs noise or silence |
| energy | `energy.mean_db`, `energy.peak_db` | RMS level in dBFS | loudness; sudden loudness is an arousal cue |
| energy | `energy.std_db`, `energy.dynamic_range_db` | level variability, 95th minus 5th percentile | variability tracks emotional movement |
| timing | `timing.speech_rate_syllables_per_sec` | energy-envelope onsets per voiced second | fast rate can read urgency or agitation |
| timing | `timing.pause_ratio`, `timing.n_pauses`, `timing.mean_pause_sec`, `timing.max_pause_sec` | silent time inside the utterance | long pauses can read hesitation, distress, or thought |
| spectral | `spectral.centroid_mean_hz` | spectral brightness | a strained or tense voice often shifts brightness |
| spectral | `spectral.flatness_mean` | tonality vs noise | breathiness or noise-like phonation |
| voice quality | `voice_quality.jitter_local` | cycle-to-cycle F0 perturbation | rough or unstable phonation |
| voice quality | `voice_quality.shimmer_local` | cycle-to-cycle amplitude perturbation | amplitude instability |
| affect | `affect.arousal_proxy` | 0..1 combination of pitch std, energy std, rate, jitter | activation level to match or down-regulate |
| affect | `affect.distress_proxy` | 0..1, adds pitch-height weighting | flag to slow down, soften, check in |

`affect.predictor = "heuristic-egemaps-inspired-v1"`. Every affect row carries the disclaimer string
Calibration to real self-report is a separate, gated step (see open gaps).

## 2. Open-source library choices and licenses

The "ship" column is the judgement that matters. A closed-source iOS app cannot include GPL or AGPL
code without releasing the whole app under that license, and openSMILE's free tier is research-only.
That rules out several good research libraries for the shipped product even though they are fine for
offline study.

| Library | Computes | License | Ship in closed app | Notes |
|---|---|---|---|---|
| numpy, scipy | framing, FFT, autocorrelation, peak finding | BSD-3-Clause | yes | used by the prototype |
| librosa | F0 (pyin/yin), onsets, spectral centroid/flatness, MFCC | ISC | yes | permissive; large dependency tree; good for offline prototyping |
| python-soundfile (libsndfile) | audio I/O | BSD-3-Clause (libsndfile LGPL-2.1) | yes, LGPL is linkable | dynamic link keeps LGPL obligations small |
| webrtcvad | voice activity detection | BSD (WebRTC) | yes | small, fast, good for pause/voiced segmentation |
| Silero VAD | voice activity detection (torch or onnx) | MIT | yes | ONNX model runs on device; strong accuracy |
| pyannote.audio | VAD, diarization, speaker change | MIT | yes | diarization needs models; heavier |
| torchaudio | resampling, spectrograms, some transforms | BSD-2-Clause | yes | if torch is already in the app |
| openSMILE (audEERING) | eGeMAPS, ComParE feature sets | research free, commercial license required | no, unless a commercial license is bought | the reference for eGeMAPS; dual license |
| praat / parselmouth | pitch, jitter, shimmer, formants | Praat GPL-3.0; parselmouth GPL-3.0 | no | GPL would force the app to GPL |
| aubio | onset, pitch, tempo | GPL-3.0 | no | GPL |
| Essentia | onset, pitch, tonal, loudness | AGPL-3.0 | no | AGPL is stronger copyleft than GPL |
| TarsosDSP | Android pitch, onset, filters | GPL-3.0 | no | GPL; Java/Android only |

Verify each license at the pinned version before release. The offline prototype here needs none of
the copyleft libraries.

## 3. Production target for the iOS app

The Anicca mobile app is the flagship. On device the natural path is Apple's own stack, which carries
no third-party license:

- AVAudioEngine plus AVAudioSession to capture and read buffers on device.
- Accelerate and vDSP for framing, FFT, and autocorrelation (fast, no extra license).
- Sound Analysis (`SNAudioStreamAnalyzer`) for built-in sound classification if useful.
- A permissive VAD such as Silero VAD (MIT) exported to Core ML or ONNX if a learned VAD is needed.

The Python prototype proves the feature math and the output schema. Porting the same frames and
formulas to vDSP is a bounded step.

## 4. Prototype

Command:

```
python3 team/scripts/prosody_analyzer.py <audio> --source-class call --lang ja --out out.json
```

It decodes any ffmpeg-readable file to 16 kHz mono on the local machine (no network), extracts every
field in section 1, deletes the decoded working WAV, and for a call recording deletes the source audio
by default. Output is one row in the shared stimulus-to-response schema
(`team/scripts/stimulus_response_log.py`), with `kind=voice_utterance`, `modality=voice`, and the
feature vector in `real_response`. A real run on the repo sample
(`files/substack-first-post/affirmation-audio.mp3`, 35.45 s, Japanese) is committed at
`team/command-code/out/T1212-ISSUE-1905.prosody.json`.

Tests in `team/scripts/test_prosody_analyzer.py` prove feature extraction, the exact shared-schema
keys, deletion of the call source by default, deletion of the decoded temp WAV, and that no raw audio
or source path leaks into the output.

## 5. Open gaps

- The affect proxies are not calibrated to any self-reported ground truth. A calibration set (speaker
  self-rating of arousal and distress, or a public labelled corpus) is required before the proxies
  drive intervention choice. Until then they are advisory only.
- Language: the acoustic features are language-agnostic, but speech-rate and pause norms differ by
  language. Calibrate per language before comparing across languages.
- Speaker identity: the prototype deliberately does not build a voiceprint. A voiceprint is a biometric
  identifier (US BIPA, Texas CUBI) and a 個人識別符号 under Japan's APPI, so it needs separate consent.
- Jitter and shimmer here are simplified frame-to-frame proxies, not the Praat cycle-based measures.

## Sources

- eGeMAPS feature set: Eyben et al., "The Geneva Minimalistic Acoustic Parameter Set (GeMAPS) for Voice
  Research and Affective Computing", IEEE Transactions on Affective Computing, 2016.
- openSMILE license (research free, commercial license): audEERING openSMILE repository license.
- librosa (ISC): https://github.com/librosa/librosa/blob/main/LICENSE.md
- Silero VAD (MIT): https://github.com/snakers4/silero-vad
- webrtcvad (BSD): https://github.com/wiseman/py-webrtcvad
- parselmouth (GPL-3.0): https://github.com/YannickJadoul/Parselmouth
- aubio (GPL-3.0): https://github.com/aubio/aubio
- Essentia (AGPL-3.0): https://github.com/MTG/essentia
- Apple Sound Analysis: https://developer.apple.com/documentation/soundanalysis
