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

See [installation instructions](docs/installation.md) for Arch Linux, Manjaro, Debian, Ubuntu, Parrot OS and NixOS. Download source distributions or Python wheels from [Releases](https://github.com/szen1zzz/media-deck/releases). This is beta software. Distribution jobs verify packages and imports; real desktop integration still requires testing.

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
