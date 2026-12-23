# Postfiatd escrow lifecycle evidence pack

EscrowCreate/EscrowFinish/EscrowCancel including token escrow
(IOU and MPT variants): amount/destination validation,
FinishAfter/CancelAfter timing rules and ordering (strict
after(), fix1571 vs legacy), Condition/Fulfillment pairing and
bounds, reserve/owner-count, deposit-authorization and
credential checks on finish, ledger entry shape, keylet
derivation, feature gates, generic transactor order,
account-delete obligation, exact result codes and branch
order, and negative cases, at a pinned commit.
Evidence: `evidence/2026-12-23-escrow/`
(REPORT.md, INDEX.md, harness/model.py,
scripts/verify-upstream-pin.sh, unedited logs, MANIFEST.sha256,
local-copy transcript; the genuine clean-clone check runs in CI,
not in that transcript). CI: harness, upstream pin, manifest,
tamper detection, clean clone; separate tamper-abort
expected-failure workflow.
`ci-evidence.md` at the repository root is a placeholder in this
initial pack: it claims no run IDs or conclusions, and is
completed with the archived CI run evidence (run IDs,
conclusions, key step output, including a run at the final
submitted commit) only after the CI runs complete on the
published repository.
