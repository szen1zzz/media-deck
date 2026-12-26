# Installation

Supported distribution targets match Spotify Block Lyrics: Arch Linux, Manjaro, Debian 13, Ubuntu 24.04 and 26.04, Parrot OS, and NixOS. Distribution container jobs verify installation, imports, and tests. Containers do not validate desktop sessions, audio hardware, Bluetooth, or X11 behavior. Check the latest Actions results before relying on a particular target.

## Debian, Ubuntu and Parrot OS

```sh
sudo apt update
sudo apt install python3 python3-venv pipx libdbus-1-dev libglib2.0-dev pkg-config build-essential fontconfig fonts-dejavu-core libgl1 libxkbcommon0 libx11-xcb1 libxrender1 libxi6 libsm6 libegl1 libopengl0 libxcb-cursor0
pipx install ./media_deck-0.1.0-py3-none-any.whl
media-deck
```

Download the wheel from Releases first. dbus-python may compile against the installed D-Bus development headers. PySide6 supplies its Qt libraries through its wheel.

## Arch Linux and Manjaro

```sh
sudo pacman -Syu
sudo pacman -S --needed python python-pipx dbus base-devel pyside6 python-dbus python-xlib
pipx install ./media_deck-0.1.0-py3-none-any.whl
media-deck
```

## NixOS

```sh
nix-build
./result/bin/media-deck
```

Run inside your graphical session. X11, a session D-Bus and a running MPRIS player are required. This beta does not support native Wayland pinning.

## Source installation

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
media-deck
```

## Removal

```sh
pipx uninstall media-deck
```

User preferences remain until explicitly removed. Closing Media Deck does not stop or uninstall the underlying music player.
