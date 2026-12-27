# Training routes outlook

Draft · [Specification](specification.md) · [Implementation](implementation.md)

- Revisit official Komoot integration if supported account authorization or partner access becomes available. A connector should provide route IDs and geometry in the same model as GPX import, so the coaching and ETA logic can serve either source.
- If automated access becomes valuable enough to justify an unofficial connector trial, evaluate maintenance, credential handling, permitted use, and failure recovery before opting in. Require route reads as the initial capability and keep GPX as a recovery path.
- Improve route matching with per-bike surface preferences, terrain suitable for interval blocks, and pace calibration from comparable rides where the data supports it. Keep rider-entered estimates available when training history is limited.
- Support longer generated routes if a provider can handle ultra distances and rider-required waypoints. Compare changes in route geometry after Komoot import before relying on a generated trace for stop planning.
