# Components

Index: `index.md` (read first) · rows: `index-full.md` (grep) · worlds: `worlds.md` · specs: `specs/` · saved code and library rules: `code/README.md`.

## Box-aware components (`⇕`): migrate on use
- The **first time a component is used in FULL**, give it a tall layout with `useBox()` and the primitives (`specs/BoxLayout.md`), check it in FULL and SPLIT, save it, and mark it `⇕` in `index.md`.
- Components never used in FULL stay as they are. No bulk migration.
- Mark what must be read with `fillBox('key' | 'payoff', id)` (`pipeline/fill-check.md`, Box checks).
- Old props keep working: with no `BoxProvider` the component draws as it did.
- Lint (`tests/test_box_layout.py`): a `⇕` component hard-codes no card size (970–975 px).
