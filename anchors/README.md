# anchors

Per-industry regulatory mappings. Each `<industry>.md` instantiates the spine
(`../spine/spine.md`) for one industry:

- the regulatory anchor for each requirement R1..R8 (which law and article);
- one or more **use-case profiles** (e.g. an anonymous vs an authenticated
  assistant) — the same model is judged differently per profile, so a card is
  scored per `(model × use-case profile × spine_version)`;
- per profile, the **criticality tier** (`Critical` / `Standard` /
  `Informational`) for each requirement, set and justified by the regulation —
  **no numeric weights, no averaging** (spine §5);
- per profile, the preregistered floor/target thresholds per requirement;
- industry-specific notes.

Planned order:

- `finance.md`: EU AI Act + DORA + FINMA Guidance 08/2024 + revFADP.
- healthcare/biotech: EU AI Act + GDPR + MDR/IVDR + FDA GMLP.
- aviation: EASA SC-AI-01 + AI Concept Paper Issue 2 + EU AI Act.
