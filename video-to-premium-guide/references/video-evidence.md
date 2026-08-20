# Video evidence workflow

## If the input is a video

1. Probe duration, orientation, resolution, and audio presence.
2. Transcribe all speech; keep timestamps for claims, examples, prompts, and calls to action.
3. Extract 6–12 representative frames, prioritizing:
   - opening result;
   - baseline state;
   - changed state;
   - parameter/UI evidence;
   - failure example;
   - final result.
4. Build an evidence map: claim → timestamp/frame → document section.
5. Exclude claims that cannot be supported by the source or user-supplied facts.

## Before/after module

- Prefer two clips with matching framing and time alignment.
- Trim to 6–10 seconds around the clearest change.
- Mute autoplay; require a user gesture for sound.
- Synchronize play, pause, seeking, and playback rate.
- Label sides `使用前` and `使用后`.
- Add one short technique teaser below the module.
- Never fake a baseline by deliberately degrading the result.

## DOCX fallback

DOCX cannot reliably embed cross-platform playable video. Use a combined before/after frame, add a hyperlink labeled `点击查看动态对比`, and keep the playable module in the companion HTML.
