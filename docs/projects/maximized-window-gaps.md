# maximized-window-gaps

**Fork:** [Plasma-Deckery/maximized-window-gaps](https://github.com/Plasma-Deckery/maximized-window-gaps)
**Upstream:** [MrAdrianPl/maximized-window-gaps](https://github.com/MrAdrianPl/maximized-window-gaps)

KWin script that adds configurable gaps around maximized windows. Without gaps, maximized windows feel cramped on a small screen — a few pixels of breathing room around the edges makes the desktop noticeably more comfortable.

## Why it's in Deckery

KDE's default tiling and maximization don't leave any margin around windows. On the Steam Deck's 800p display, this makes the screen feel cluttered. The gaps script adds a consistent inset that improves readability and visual comfort.

## What was changed

Upstream skipped windows by a size check that excluded them on the Steam Deck's screen geometry (1280×800), so no gaps were applied. The Deckery fork drops that check and excludes only shell and system windows, unmaximizes a window before applying the gaps, and works on a copy of the window geometry.
