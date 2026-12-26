# Security and verification

The application runs as the desktop user and does not need root privileges at runtime. It reads metadata and controls playback through the local session D-Bus. Album images are fetched by HTTPS from Spotify image hosts or read from local artwork files. No audio is downloaded, recorded, or processed.

Configuration is saved under ~/.config/media-deck. Artwork remains in memory. The controller does not request Spotify credentials.

Review the source and build from a tag if preferred. Releases contain SHA256SUMS and GitHub artifact attestations. Verify an asset using `gh attestation verify FILE --repo szen1zzz/media-deck`. A checksum alone does not prove authenticity. Never treat a download count or passing badge as an audit.

CodeQL, Bandit and pip-audit run in CI. Dependency findings are not automatically suppressed. Dependabot checks Python dependencies and workflow actions weekly. Security reports are retained as workflow artifacts. Runtime behavior on real audio and window systems requires manual testing in addition to container checks.
