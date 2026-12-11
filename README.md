# Aphrodite

![Afrodit walks, sits, yawns and falls asleep](docs/afrodit.gif)

A small pixel-art cat that lives on its own along the bottom edge of your desktop.

> [!IMPORTANT]
> **Linux only for now.** Aphrodite currently runs only on **Ubuntu 22.04 with GNOME** (Wayland or X11).
> Install the single-file Ubuntu build (see [Install](#install)) or run it from source (see [Installation from source](#installation-from-source)).
> Other Linux desktops may work but are untested. **Windows and macOS are not supported yet.**
>
> Planned: a Windows version.

## Afrodit

Afrodit was my roommate during my university years. I lost her when she was only two years old, and since then
I haven't found the courage to adopt another cat.

She was a very calm cat. She loved watching documentaries and sleeping next to me. She had only a few toys;
most of the time I played with her using a string. She loved her comfort: whenever I got into bed, she would lie
down beside me and watch shows and movies on my phone with me.

This project brings her back to life on my desktop.

## What she does

- Wanders along the bottom of the screen, sits, loafs and sleeps; stretches, yawns and licks her paw.
- Rests most of the time (about 70%) so she doesn't distract you. Now and then she runs or chases an
  imaginary mouse.
- When your cursor rests nearby, she crouches, wiggles and may pounce on it.
- Sometimes she turns to watch you, slow-blinks and kneads.
- She has food and water bowls and a litter box: she gets hungry, thirsty and uses the litter box. You take care
  of her needs from the status panel or the tray menu.
- When you step away from the computer, she goes to sleep too.
- Click her to pet her: she sits, leans in and purrs. Rest your cursor near her and she may rub her head on it.
- "Show all animations" in the tray menu plays every animation once, so you can see them all.
- The interface is available in English and Turkish (flag buttons in the status panel).
- You can pick her up by the scruff and drag her around, and slide her bowls and litter box anywhere along the
  bottom of the screen; clicks pass through to the windows below everywhere else.

## In numbers

| | |
|---|---|
| Animations | 86, all hand-built in the studio and approved frame by frame |
| Size | 112×112 px frames, the cat is about 100 px tall, shown 1:1 |
| CPU | about 1.5% while resting, about 5% while she walks |
| Memory | about 140 MB |
| Network / AI | none — no network connection is ever opened |
| Tests | 238 app tests + 42 studio tests |

## Screenshots

![Afrodit on an Ubuntu desktop with her bowls and litter box](docs/screenshot-desktop.png)

![Close-up at 2×: sitting and watching you, and running](docs/screenshot-closeup.png)

| Status panel | Refill mini game |
|---|---|
| <img src="docs/screenshot-panel.png" alt="Status panel with her needs and quick buttons" width="304"> | <img src="docs/screenshot-minigame.png" alt="Mini game: pour water into her bowl" width="374"> |

## Install

**Ubuntu 22.04 (GNOME, x86_64) — no Python, no terminal commands needed.**

1. Download the `aphrodite` file from the [latest release](https://github.com/ghannalp/aphrodite/releases/latest)
   (one executable, ~55 MB, Python and Qt are inside).
2. Right-click it → *Properties* → *Permissions* → tick *Allow executing file as program*.
3. Double-click it. Afrodit appears on the bottom edge of your screen (the first start takes a couple of seconds).
4. Optional, to find her by searching "Afrodit" in the Activities overview and to keep a permanent copy:
   open a terminal in the download folder and run `./aphrodite --install`.
   This copies the file to `~/.local/bin/aphrodite` and adds a menu entry.
5. In the tray menu, "Start on login" makes her start automatically (it points at the installed copy).

To remove her: `~/.local/bin/aphrodite --uninstall` (add `--purge` to also delete `~/.config/aphrodite`).
Build it yourself with `tools/build_linux.sh` (output: `dist/aphrodite`).

## Installation from source

Requires **Ubuntu 22.04 with GNOME** (the only tested setup) and Python 3.10.

```bash
sudo apt install python3.10-venv libxcb-cursor0
```

```bash
git clone https://github.com/ghannalp/aphrodite.git && cd aphrodite
```

```bash
python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt
```

```bash
./run.sh
```

Open the menu from the tray icon; "Start on login" makes her start automatically.
The tray icon needs the AppIndicator extension in GNOME (enabled by default on Ubuntu).

**Wayland note:** the app runs through XWayland. On Wayland the cursor position can only be read while the
cursor is over an XWayland window, so cursor games may sometimes react late. The edge-hidden panel closes when the cursor leaves it (or
press its `-` button).

## How it was made

- **App:** Python 3.10 + PySide6 (`app/`). The cat lives in a transparent window of her own size. A small
  "brain" picks her behavior from her needs (energy, hunger, thirst…).
- **Drawing:** a browser-based puppet studio (`studio/`). The cat is built from bezier-shaped parts and joints,
  and every frame is reduced 1:1 to pixels. The poses were measured from photos of Afrodit; her eyes are ice blue.
- **Frame format:** [`docs/sprite-format.md`](docs/sprite-format.md).
- **Demo GIF:** `.venv/bin/python tools/make_readme_gif.py`.
- **Tests:** `.venv/bin/pip install -r app/requirements-dev.txt`, then `.venv/bin/python -m pytest`;
  for the studio, `node --test studio/test`.
- Built together with Claude Code.

## License

- Code: [MIT](LICENSE)
- Artwork (`app/assets/` and `studio/js/cat/`): [CC BY 4.0](LICENSE-ART.md)
