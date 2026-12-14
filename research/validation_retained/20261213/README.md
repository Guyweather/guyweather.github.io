# Two-cycle research archive

Run 49054524986, artifact 16650519605, retrieved 13 December 2026 Guyana time.
SHA-256 bb21798f9d7939f7bf9eb50dd9d2a41061018fd03c1423bc045ee1af1219b1e2
Git blob a65c826719b3c0f5651d06bbddd4ec1d76e81fb4

The archive contains the raw point extracts from NOAA GFS, ERA5 responses via Open-Meteo and the matched records. All three ZIP members passed CRC checks. Run from the repository root with Python 3.11+ and assertions enabled.

    python research/audit_expansion_provenance.py research/validation_retained/20261213/expansion-16650519605.zip

720 matches passed. These data support diagnostics only. They do not establish the issuance times of the training archive. Validation owner can reuse the retained ZIP without a new acquisition.
