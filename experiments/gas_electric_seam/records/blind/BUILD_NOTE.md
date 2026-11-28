# Build note: who runs the blind input build (28 November 2026)

Protocol Section 2C ("Known limits") names the input builder as the key holder and says the person running the engine sees only codes. In practice the key holder, Juanita Rubio, holds the key but does not run notebooks.

Decision (Ronald L. Brogdon, 28 Nov 2026): the engine operator starts the build himself on a rented Google Cloud machine (Colab Enterprise, n2-standard-32), unattended. Safeguards:

- The build notebook (`notebooks/GES_Blind1_Build.ipynb`, scripts `src/ges_setup.py`, `src/ges_blind_build.py`) prints only progress counts and fingerprints, never scenario details.
- It regenerates the key with the frozen `src/blind_draw.py` (SHA-256 checked against FREEZE.md) from the published drand randomness, and stops unless the key matches `1fbe54c8…0124a1` (DRAW_RECORD.md). No key file or password is handled by hand.
- It starts from `records/replication/testbed_state.zip` (SHA-256 `770b5a40…32147401`), fetched from this repository and checked.
- Scenario details leave the machine only in `builder_sealed.zip`, which the operator forwards unopened to the key holder. The runtime is then deleted.

This weakens the separation in Section 2C: the draw is reproducible from public values, so blinding rests on the operator not opening the sealed file. The readings cannot be steered, because the engine, gate rule, alarms and pass criteria were frozen and fingerprinted before the draw (FREEZE.md).
