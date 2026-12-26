# Media Deck

[![Tests](https://github.com/szen1zzz/media-deck/actions/workflows/tests.yml/badge.svg)](https://github.com/szen1zzz/media-deck/actions/workflows/tests.yml)
[![Security checks](https://github.com/szen1zzz/media-deck/actions/workflows/security.yml/badge.svg)](https://github.com/szen1zzz/media-deck/actions/workflows/security.yml)
![License](https://img.shields.io/badge/license-MIT-silver)
![Platform](https://img.shields.io/badge/platform-Linux-black)

A compact local media controller for Linux X11 desktops.

## Demonstration

![Animated application demonstration](assets/demo.gif)

The animation demonstrates synthetic track metadata, cover artwork, playback states, repeat, shuffle, appearance settings, and resizing. It contains no music, personal playback data, or third party album artwork.

## Features

Cover artwork, track metadata, previous track, play/pause, next track, repeat off/all/one, shuffle, color presets, custom RGB, and resizing. The window stays above other windows and on every desktop. Spotify is preferred when multiple MPRIS players are available.

## Screenshots

| Standard appearance | Alternate color and larger window |
| :---: | :---: |
| ![Media Deck with synthetic track metadata](assets/screenshot.png) | ![Media Deck with an alternate color and larger window](assets/colors-and-size.png) |

These images render the actual application widget with synthetic metadata and an original placeholder cover. The player controls operate through the local MPRIS interface when a supported media player is running.

## Installation

Supported distribution targets match Spotify Block Lyrics: Arch Linux, Manjaro, Debian 13, Ubuntu 24.04 and 26.04, Parrot OS, and NixOS. Distribution container jobs verify installation, imports, and tests. Containers do not validate desktop sessions, audio hardware, Bluetooth, or X11 behavior. Check the latest Actions results before relying on a particular target.

### Debian, Ubuntu and Parrot OS

```sh
sudo apt update
sudo apt install python3 python3-venv pipx libdbus-1-dev libglib2.0-dev pkg-config build-essential fontconfig fonts-dejavu-core libgl1 libxkbcommon0 libx11-xcb1 libxrender1 libxi6 libsm6 libegl1 libopengl0 libxcb-cursor0
pipx install ./media_deck-0.1.0-py3-none-any.whl
media-deck
```

Download the wheel from Releases first. dbus-python may compile against the installed D-Bus development headers. PySide6 supplies its Qt libraries through its wheel.

### Arch Linux and Manjaro

```sh
sudo pacman -Syu
sudo pacman -S --needed python python-pipx dbus base-devel pyside6 python-dbus python-xlib
pipx install ./media_deck-0.1.0-py3-none-any.whl
media-deck
```

### NixOS

```sh
nix-build
./result/bin/media-deck
```

Run inside your graphical session. X11, a session D-Bus and a running MPRIS player are required. This beta does not support native Wayland pinning.

### Source installation

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
media-deck
```

### Removal

```sh
pipx uninstall media-deck
```

User preferences remain until explicitly removed. Closing Media Deck does not stop or uninstall the underlying music player.

## Security and privacy

See [security and verification](docs/security.md), [security policy](SECURITY.md), and the current Actions results. No independent audit is claimed. Checksums and provenance attestations accompany automated releases. Runtime access is limited to the current user's desktop session and documented functionality.

## Contributors

| Contributor | Role |
| :--- | :--- |
| [szen1zzz](https://github.com/szen1zzz) | Project direction, requirements, testing and maintenance |
| [ChatGPT and Codex](https://openai.com/codex/) by OpenAI | AI assistance with implementation, documentation and tests |

See [CONTRIBUTORS.md](CONTRIBUTORS.md). AI acknowledgement is separate from GitHub's automatic contributor statistics.

## License

MIT. See [LICENSE](LICENSE).
