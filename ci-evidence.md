# CI Evidence Archive
Repo https://github.com/araupooo/postfiatd-escrow-lifecycle-evidence evidence `evidence/2026-12-23-escrow/` pinned postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. Cited runs at `4633a9b51f72e1c1bb2fea11f1ffa1a2d8f9931c`; archive commit 7490402158f8766e5c3c90ae7b243fa8f9f7ca46 triggered final run below.
Evidence ID 51372994028 https://github.com/araupooo/postfiatd-escrow-lifecycle-evidence/actions/runs/51372994028 Success: harness, upstream pin, manifest, tamper detection, clean clone.
Tamper ID 51373220098 https://github.com/araupooo/postfiatd-escrow-lifecycle-evidence/actions/runs/51373220098 Failure expected: tampered REPORT.md manifest verification nonzero.
Harness 43/43 digest `6edc9cc0bc07f3f179008f00cd506678a21c883e53b6f6aff437323b32783f49`.
Final-commit evidence ID 51384668843 https://github.com/araupooo/postfiatd-escrow-lifecycle-evidence/actions/runs/51384668843 Success at commit 7490402158f8766e5c3c90ae7b243fa8f9f7ca46: harness, upstream pin, manifest, tamper detection, clean clone all passed.
Tamper-abort step output: sha256sum -c MANIFEST.sha256 on one-byte-tampered copy reported REPORT.md FAILED with remaining files OK and exited nonzero (exit 1); workflow conclusion Failure as expected, run 51373220098.
