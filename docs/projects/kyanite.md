# Kyanite

**Fork:** [Plasma-Deckery/kyanite](https://github.com/Plasma-Deckery/kyanite)
**Upstream:** [MurderFromMars/Kyanite](https://github.com/MurderFromMars/Kyanite)

KWin script for dynamic workspace management. Kyanite ensures there is always at least one empty workspace available — you never have to create or delete workspaces manually. Windows are placed automatically.

## Why it's in Deckery

Kyanite's dynamic management means workspaces grow and shrink automatically as you open and close apps — one less thing to think about. Deckery's L1 + D-pad desktop bindings come in three layouts, horizontal (the default), vertical and grid (see [Exclusive groups](../configuration.md#exclusive-groups)). The fork's single-column grid goes with the vertical layout.

## What was changed

The upstream Kyanite supports multiple grid layouts. The Deckery fork patches in a **single-column vertical grid** layout, so workspace switching always moves up/down rather than left/right.

Contributed back upstream and merged as [MurderFromMars/Kyanite#3](https://github.com/MurderFromMars/Kyanite/pull/3).
