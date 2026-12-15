# Twin follows a v2 composition

By default a Hindi twin follows the English `work/remotion/` and `out/`. When English is re-composed (v2 in `work/v2/remotion/`, final in `out/v2/`), point the twin at it once:

`vt-python tools/project_state.py set-composition projects/<english> work/v2/remotion out/v2`

Both folders are relative to the English project and must exist (`<remotion>/src`, `<out>`). The choice is stored as `composition` in the English `project-state.json` and as a `**Composition:** <remotion> · <out>` line in its `log.md` (restored by `sync-handoff`).

Every twin tool reads it through `tools/twin/common.py` (`english_remotion`, `english_out`, `english_thumb`): `gate.py`, `setup_remotion.py` (links `src/`; re-run it, `--verify` compares against the v2 code), `map_cues.py`, `trailer_ranges.py`, `outputs.py`/`move_outputs.py`, `make_srt.py` and the `vt_validate` twin check. The Hindi files land next to the English final (`out/v2/`). Covers, social copy and the carousel stay in `out/`.
