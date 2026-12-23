# Postfiatd escrow lifecycle: source-traced evidence

Pinned upstream: postfiatorg/postfiatd
`0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line
citations below were verified by grep/direct reads on a local
checkout of that commit. Labels: [FAKTA] verified in source,
[ESTIMASI] modelled/reported number, [ANALISIS] interpretation.
Harness: `harness/model.py`, 43 cases, synthetic stdlib model;
it does not execute postfiatd code or observe any ledger.
Transactor paths below are `src/xrpld/app/tx/detail/` and macro
paths `include/xrpl/protocol/detail/` unless given in full.
Escrow.cpp is 1,449 lines; Escrow.h declares the three classes
at Escrow.h:27-107.

## S1. Types, entry, keylet, gates

[FAKTA] ttESCROW_CREATE 1 (transactions.macro:66-77),
ttESCROW_FINISH 2 (:80-90), ttESCROW_CANCEL 4 (:120-127); all
Delegation::delegatable, noPriv, and the feature field is
`uint256{}` in all three, unlike feature-gated types that name
an amendment there [ANALISIS: no tx-type feature gate; gating
is inside the transactors, S2-S6]. Create requires
sfDestination and sfAmount (amount soeMPTSupported); sfCondition,
sfCancelAfter, sfFinishAfter, sfDestinationTag are optional.
Finish requires sfOwner and sfOfferSequence; sfFulfillment,
sfCondition, sfCredentialIDs are optional. Cancel requires
sfOwner and sfOfferSequence and has no optional fields, so a
cancel carries no condition, credential, or amount input.
[FAKTA] ltESCROW 0x0075 entry (ledger_entries.macro:347-363):
sfAccount, sfDestination, sfAmount, sfOwnerNode,
sfPreviousTxnID, sfPreviousTxnLgrSeq soeREQUIRED; sfSequence,
sfCondition, sfCancelAfter, sfFinishAfter, sfSourceTag,
sfDestinationTag, sfDestinationNode, sfTransferRate,
sfIssuerNode soeOPTIONAL; no soeDEFAULT field.
[FAKTA] Keylet: keylet::escrow(src, seq) =
{ltESCROW, indexHash(LedgerNameSpace::ESCROW, src, seq)}
(include/xrpl/protocol/Indexes.h:234-236;
src/libxrpl/protocol/Indexes.cpp:396-400), namespace byte
ESCROW = 'u' (Indexes.cpp:74). The derivation inputs are only
the creator account and a 32-bit sequence value; destination,
amount and times are entry contents, not key inputs [ANALISIS].
Create uses ctx_.tx.getSeqValue() (sequence or ticket value,
Escrow.cpp:529-531 comment and code); finish/cancel look up
keylet::escrow(sfOwner, sfOfferSequence) (Escrow.cpp:1032,
1300, 1328), so the caller must name the creator and the
creating sequence/ticket value exactly.
[FAKTA] Features (features.macro): TokenEscrow :47 and fix
TokenEscrowV1 :40, IncludeKeyletFields fix :38, MPTokensV1 :64,
all Supported::yes, VoteBehavior::DefaultNo; Credentials :61,
fix1543 :121, fix1571 :122, DepositAuth :124, Supported::yes,
VoteBehavior::DefaultYes; CryptoConditionsSuite :142,
VoteBehavior::Obsolete. Escrow (:155), CryptoConditions (:152),
fix1201 (:159) and fix1523 (:161) are XRPL_RETIRE.
[ANALISIS] Supported/vote values are source defaults only;
activation on any live network is not claimed here, and every
gated branch below is reported for both states where the code
keeps both.
[FAKTA] Generic preflight order: tx-type feature,
checkExtraFeatures, preflight1 (flags), specific preflight,
preflight2, preflightSigValidated (Transactor.h:410-435),
temDISABLED first. Only EscrowFinish overrides
checkExtraFeatures (Escrow.cpp:635-640): sfCredentialIDs
present requires featureCredentials. All three override
getFlagsMask identically (Escrow.cpp:121-126, 642-647,
1228-1233): fix1543 on means tfUniversalMask only; fix1543 off
returns 0, commented "Allow any flags". EscrowCreate has
ConsequencesFactory Custom (Escrow.h:30) with
makeTxConsequences returning the XRP amount, or zero for token
amounts (Escrow.cpp:81-86); finish/cancel are Normal
(Escrow.h:57,90).
[FAKTA] after(now, mark) is strict: now.time_since_epoch()
count > mark (include/xrpl/ledger/View.h:1193-1199;
src/libxrpl/ledger/View.cpp:3955-3959). Every timing equality
below follows from that one comparison plus the branch shape.
[FAKTA] Condition bounds: types preimageSha256=0,
prefixSha256=1, thresholdSha256=2, rsaSha256=3,
ed25519Sha256=4 and maxSerializedCondition=128
(src/xrpld/conditions/Condition.h:34-52);
maxSerializedFulfillment=256
(src/xrpld/conditions/Fulfillment.h:41). Deserialization
enforces the size caps in Condition.cpp:186 area and
Fulfillment.cpp:100 area (documented-only in the harness).

## S2. EscrowCreate preflight (Escrow.cpp:128-194)

Branch order is amount, then times, then the fix1571 shape
rule, then condition parsing; the first failure wins.
[FAKTA] Non-XRP amount with featureTokenEscrow off returns
temBAD_AMOUNT, not temDISABLED (:132-135) — the amendment-
blocked create is indistinguishable by code from a bad amount
at preflight [ANALISIS]. Token escrow is therefore present in
source for both IOU (Issue) and MPT amounts.
[FAKTA] Issue helper (:92-104): native amount or amount <= 0
is temBAD_AMOUNT, checked before badCurrency() ==
temBAD_CURRENCY. MPT helper (:106-119): featureMPTokensV1 off
is temDISABLED, checked before the amount test; native,
amount > maxMPTokenAmount (0x7FFF'FFFF'FFFF'FFFF,
include/xrpl/protocol/Protocol.h:257), or amount <= 0 is
temBAD_AMOUNT. XRP amount <= 0 is temBAD_AMOUNT (:145-149).
Zero and negative amounts are rejected for every asset kind;
there is no zero-amount escrow path in preflight.
[FAKTA] Both sfCancelAfter and sfFinishAfter absent is
temBAD_EXPIRATION (:151-153). Both present with CancelAfter
<= FinishAfter is temBAD_EXPIRATION (:155-159): equality is
rejected, cancel must be strictly after finish.
[FAKTA] With fix1571 on, no sfFinishAfter and no sfCondition
is temMALFORMED (:161-169), even if sfCancelAfter is present:
a cancel-only escrow needs a condition. With fix1571 off that
shape passes preflight. FinishAfter-only and
condition-plus-cancel shapes pass in both states.
[FAKTA] A present sfCondition must deserialize, else
temMALFORMED (:171-184); a non-preimageSha256 type without
featureCryptoConditionsSuite is temDISABLED (:186-190), checked
only after successful deserialization. Because times are
checked first, a malformed condition with both times absent
returns temBAD_EXPIRATION, not temMALFORMED [ANALISIS from
branch order; harness case
create_preflight_condition_and_suite].

## S3. EscrowCreate preclaim (Escrow.cpp:363-396)

[FAKTA] Order: destination account missing is tecNO_DST
(:370-372); pseudo-account destination is tecNO_PERMISSION
(:374-380, comment says not amendment-gated); then, for
non-XRP only, featureTokenEscrow off is temDISABLED (:383-384,
LCOV_EXCL) and the asset helper result propagates. An XRP
create preclaims successfully even with TokenEscrow off, and a
missing destination beats the token gate [ANALISIS].
[FAKTA] Issue helper (:204-280) order: issuer == creator
tecNO_PERMISSION; issuer account missing tecNO_ISSUER;
lsfAllowTrustLineLocking unset on issuer tecNO_PERMISSION;
no trust line tecNO_LINE; balance-sign/address-order
tecNO_PERMISSION (both LCOV_EXCL); requireAuth creator then
destination (propagated); frozen creator then destination
tecFROZEN; spendable <= 0 or spendable < amount
tecINSUFFICIENT_FUNDS; !canAdd tecPRECISION_LOSS.
[FAKTA] MPT helper (:282-361) order: issuer == creator
tecNO_PERMISSION; issuance missing tecOBJECT_NOT_FOUND;
lsfMPTCanEscrow unset tecNO_PERMISSION; issuance issuer
mismatch tecNO_PERMISSION (LCOV_EXCL); creator holds no
MPToken tecOBJECT_NOT_FOUND; requireAuth (WeakAuth) creator
then destination; frozen creator then destination tecLOCKED
(not tecFROZEN); canTransfer propagated; spendable tests
tecINSUFFICIENT_FUNDS. There is no canAdd/precision test on
the MPT path [ANALISIS from absence in :343-361].

## S4. EscrowCreate doApply (Escrow.cpp:451-613)

[FAKTA] Time gates run first, against parentCloseTime. With
fix1571 on: CancelAfter present and after(close, CancelAfter)
is tecNO_PERMISSION, then the same for FinishAfter
(:461-469) — cancel is checked before finish, and equality
(close == mark) passes because after() is strict, despite the
comment at :455-460 describing strictly-greater times
[ANALISIS: code, not comment, is the evidence]. Legacy branch
(:470-489, LCOV_EXCL): close >= mark fails, so equality is
rejected pre-fix1571.
[FAKTA] Creator entry missing is tefINTERNAL (:492-494,
LCOV_EXCL). Reserve: mSourceBalance <
accountReserve(ownerCount + 1) is tecINSUFFICIENT_RESERVE
(:496-503); equality passes. Then XRP only: mSourceBalance <
reserve + amount is tecUNFUNDED (:505-509); equality passes,
so reserve-exact-plus-amount succeeds and one drop less is
tecUNFUNDED while reserve-minus-one is
tecINSUFFICIENT_RESERVE. Token creates skip the unfunded test
because the token balance was checked in preclaim [ANALISIS].
[FAKTA] Destination rechecked in apply: missing tecNO_DST
(LCOV_EXCL), lsfRequireDestTag without sfDestinationTag
tecDST_TAG_NEEDED, and lsfDisallowXRP is obeyed (tecNO_TARGET)
only while featureDepositAuth is OFF (:512-527); with
DepositAuth on, DisallowXRP does not block creation. Note
deposit-authorization (lsfDepositAuth) is not checked at
create at all — only at finish (S6) [ANALISIS from absence].
[FAKTA] Entry construction (:531-552): amount, account,
condition, source tag, destination, cancel/finish times,
destination tag copied from the tx; sfSequence stored only
with fixIncludeKeyletFields; sfTransferRate stored only for
non-XRP with TokenEscrow on and a non-parity rate. The entry
is inserted before directory insertion (:554), so a
tecDIR_FULL return from owner (:556-565), destination
(:567-576, skipped for self-send), or issuer directory
(:578-590, IOU only, skipped when issuer is creator or
destination; never for MPT) leaves the entry inserted in the
apply view with earlier nodes set [FAKTA as code order;
whether a tec failure commits is framework behaviour outside
this pack]. Locking runs after directories: XRP deducts
sfBalance directly (:592-594); token lock helpers
(:399-449) return tecINTERNAL if issuer == sender, else
rippleCredit (Issue) or rippleLockEscrowMPT (MPT) results
propagate. Owner count increments by exactly 1 on the creator
only (:609-612), regardless of destination/issuer directory
entries; reserve is therefore charged to the creator alone
[ANALISIS].

## S5. EscrowFinish preflight, fee, preclaim

[FAKTA] Preflight (:649-661): sfCondition and sfFulfillment
must be both present or both absent, else temMALFORMED. It
does not parse either blob. preflightSigValidated (:663-693)
runs checkCondition (deserialize condition, deserialize
fulfillment, validate; :617-633) only to cache
SF_CF_VALID/SF_CF_INVALID in the hash router — pass or fail
does not change the preflight result — then
credentials::checkFields propagates its error.
[FAKTA] calculateBaseFee (:695-706): a present fulfillment
adds base * (32 + size/16) (integer division) on top of the
transactor base fee; no fulfillment, no surcharge. [ESTIMASI]
At base 10, sizes 0/16/512 give totals 330/340/650 in the
harness arithmetic; live base fee is not claimed.
[FAKTA] Preclaim (:773-806) order: with featureCredentials
on, credentials::valid for the finisher (sfAccount) first and
its error propagates, before any escrow lookup. Then only if
featureTokenEscrow is on: missing escrow is tecNO_TARGET and
a non-XRP amount runs the asset helper. With TokenEscrow off,
preclaim never checks existence, so a nonexistent XRP escrow
passes preclaim and fails in doApply (S6) [ANALISIS].
[FAKTA] Finish asset helpers (:716-771): issuer == destination
returns tesSUCCESS immediately (both kinds). Issue: requireAuth
destination propagated, deep-frozen destination tecFROZEN.
MPT: issuance missing tecOBJECT_NOT_FOUND, requireAuth
(WeakAuth) destination, frozen destination tecLOCKED. The
finisher's own auth/freeze state is not checked; only the
destination's [ANALISIS from helper inputs].

## S6. EscrowFinish doApply (Escrow.cpp:1030-1224)

[FAKTA] Missing escrow: tecINTERNAL if TokenEscrow is on
(preclaim should have caught it; LCOV_EXCL), else
tecNO_TARGET (:1032-1039). The same nonexistent escrow
therefore yields different codes depending on the amendment
state [ANALISIS].
[FAKTA] Timing with fix1571 (:1041-1055): FinishAfter present
and not after(now, FinishAfter) is tecNO_PERMISSION — finish
at exactly FinishAfter is too soon; CancelAfter present and
after(now, CancelAfter) is tecNO_PERMISSION — finish at
exactly CancelAfter still succeeds, one second later it is
expired. No FinishAfter means no lower gate; no CancelAfter
means no expiry. Legacy branch (:1056-1075, LCOV_EXCL) has the
cancel test inverted (now <= CancelAfter fails), so a legacy
finish could only succeed after CancelAfter; fix1571 is the
correction, per the comment at :1042-1044.
[FAKTA] Condition checks (:1077-1114) run after timing:
cached/recomputed invalid fulfillment is
tecCRYPTOCONDITION_ERROR; condition presented when the entry
has none is tecCRYPTOCONDITION_ERROR; entry condition not
byte-identical to the presented condition (including absent)
is tecCRYPTOCONDITION_ERROR. A bad fulfillment on an
early/expired escrow therefore reports tecNO_PERMISSION, not
the crypto error [ANALISIS from order]. Timing, not the
condition, is the first finish gate in apply.
[FAKTA] Destination entry missing is tecNO_DST (:1126-1130;
escrows cannot fund new accounts, comment :1126). Then with
featureDepositAuth on, verifyDepositPreauth(tx, view,
account_, destID, sled) propagates its error (:1132-1138):
the deposit-auth source is the finisher (account_), not the
escrow creator, so who finishes matters for authorization
[ANALISIS]. verifyDepositPreauth itself
(src/libxrpl/ledger/CredentialHelpers.cpp:360-394) returns
tecEXPIRED for expired presented credentials before the
lsfDepositAuth test, bypasses when finisher == destination or
the flag is unset, else needs an account preauth entry or a
matching credential set, else tecNO_PERMISSION.
[FAKTA] Release: owner directory removal, then destination
directory removal if sfDestinationNode present; either failure
is tefBAD_LEDGER (:1142-1166, LCOV_EXCL). XRP credits
destination sfBalance directly (:1169-1171). Non-XRP with
TokenEscrow off is temDISABLED after both directory removals
(:1173-1175, LCOV_EXCL); otherwise the unlock helper runs with
the locked sfTransferRate (or parity) and createAsset =
(destination == finisher) (:1176-1199), then issuer directory
removal if present, failure tefBAD_LEDGER (:1200-1211).
Creator owner count decrements by 1, entry erased,
tesSUCCESS (:1216-1223). No branch checks that the finisher is
the creator or destination: any account may finish, and the
amount always goes to the entry destination [ANALISIS from
absence of an account check in :1030-1224].
[FAKTA] Unlock helpers: Issue (:823-954) issuer == sender
tecINTERNAL, issuer == receiver tesSUCCESS with no credit;
missing trust line is created only when createAsset (finisher
is destination) and destination covers reserve for one more
owner object, else tecNO_LINE_INSUF_RESERVE; still missing is
tecNO_LINE; transfer fee is deducted from the locked amount
when neither party is issuer and locked rate is non-parity
(finalAmt < amount, comment :903-905); line-limit test
tecLIMIT_EXCEEDED runs only when not createAsset. MPT
(:956-1028): missing MPToken created only when createAsset,
reserve failure tecINSUFFICIENT_RESERVE, creation increments
destination owner count; still missing (and receiver not
issuer) tecNO_PERMISSION; rippleUnlockEscrowMPT debits the
locked amount = full amount with fixTokenEscrowV1 on, else
finalAmt (:1023-1027), so pre-fix a transfer fee could leave
locked-amount accounting short by the fee [ANALISIS].

## S7. EscrowCancel (Escrow.cpp:1228-1447)

[FAKTA] Preflight always returns tesSUCCESS (:1235-1239); all
cancel validation is preclaim/apply. Preclaim (:1298-1323)
mirrors finish: only with TokenEscrow on, missing escrow
tecNO_TARGET, non-XRP helper on the entry creator. Helpers
(:1242-1297): issuer == creator tecINTERNAL; Issue requireAuth
creator propagated; MPT issuance missing tecOBJECT_NOT_FOUND
then requireAuth (WeakAuth) creator. No freeze check on cancel
[ANALISIS from absence].
[FAKTA] doApply (:1326-1447): missing escrow tecINTERNAL with
TokenEscrow on, else tecNO_TARGET. With fix1571: no
CancelAfter is tecNO_PERMISSION (never cancellable), and not
after(now, CancelAfter) is tecNO_PERMISSION — cancel at
exactly CancelAfter is too soon, one second later succeeds
(:1340-1350). Legacy branch (:1351-1362) is equivalent for
cancel: no CancelAfter or now <= CancelAfter fails. There is
no FinishAfter test in cancel: once past CancelAfter, cancel
wins even though finish would also have been time-valid
before expiry [ANALISIS].
[FAKTA] Refund always goes to the entry sfAccount (creator):
XRP credits creator sfBalance (:1398-1400); token unlock runs
with sender == receiver == creator, parity rate, createAsset
= (creator == caller) (:1401-1425), issuer directory removal
after unlock. Directory removal failures are tefBAD_LEDGER;
non-XRP with TokenEscrow off is temDISABLED after owner and
destination directory removals. Creator owner count
decrements by 1 and the entry is erased (:1440-1446). No
branch checks the caller: any account may cancel after
expiry, but only the creator is refunded [ANALISIS]. Combined
with S6, at exactly CancelAfter finish can still succeed and
cancel cannot; after CancelAfter the reverse holds — the
boundary second belongs to finish [ANALISIS from strict
after() in both].

## S8. Obligation, invariant, result codes

[FAKTA] ltESCROW is absent from nonObligationDeleter
(DeleteAccount.cpp:197-226; deletable types are offer, signer
list, ticket, deposit preauth, NFToken offer, DID, oracle,
credential, delegate), so an escrow in the owner directory
makes account deletion return tecHAS_OBLIGATIONS
(DeleteAccount.cpp:351-352). This applies to the creator,
whose directory always holds the entry; a destination-only
directory entry (sfDestinationNode) is in the destination's
owner directory, so it likewise blocks destination deletion
while present [ANALISIS from dirInsert at Escrow.cpp:567-576
plus the same deleter table].
[FAKTA] NoZeroEscrow invariant (InvariantCheck.cpp:359-447;
InvariantCheck.h:423-426): before/after ltESCROW amounts must
be valid — XRP in (0, INITIAL_XRP), IOU positive and not
badCurrency, MPT positive and <= maxMPTokenAmount; violation
fails finalize. It also checks MPTokenIssuance/MPToken locked
amounts against outstanding/balance (:405-431).
[FAKTA] Exact codes (include/xrpl/protocol/TER.h):
temMALFORMED -299 (:87), temBAD_AMOUNT -298, temBAD_CURRENCY
-297, temBAD_EXPIRATION -296 (sequence :89-91),
temINVALID_FLAG -276, temDISABLED -273 (:111-114 sequence),
tefBAD_LEDGER -195, tefINTERNAL -192 (from tefFAILURE -199
:166 sequence), tesSUCCESS 0 (:244), tecDIR_FULL 121 (:287),
tecNO_DST 124 (:290), tecNO_LINE_INSUF_RESERVE 126 (:292),
tecUNFUNDED 129 (:295), tecNO_ISSUER 133 (:299), tecNO_AUTH
134 (:300), tecNO_LINE 135 (:301), tecFROZEN 137 (:303),
tecNO_TARGET 138 (:304), tecNO_PERMISSION 139 (:305),
tecINSUFFICIENT_RESERVE 141 (:307), tecDST_TAG_NEEDED 143
(:309), tecINTERNAL 144 (:310), tecCRYPTOCONDITION_ERROR 146
(:312), tecEXPIRED 148 (:314), tecHAS_OBLIGATIONS 151 (:317),
tecINSUFFICIENT_FUNDS 159 (:325), tecOBJECT_NOT_FOUND 160
(:326), tecLOCKED 192 (:358), tecBAD_CREDENTIALS 193 (:359),
tecLIMIT_EXCEEDED 195 (:361), tecPRECISION_LOSS 197 (:363).

## What this does not prove

[ANALISIS] The harness is a synthetic stdlib model of branch
order, comparisons and state deltas transcribed from the
pinned source; it does not compile or execute postfiatd, sign
or apply a transaction, call RPC, or observe any ledger.
Condition/fulfillment deserialization and validation, keylet
hashing, transfer-rate arithmetic (modelled as an input fee),
directory page mechanics, reserve schedule values, credential
validity internals, and requireAuth/freeze/canTransfer
internals are inputs or documented-only, not re-derived.
Partial-mutation flags record code order inside doApply; they
do not prove what a failed tec/tef transaction commits, which
is transactor-framework behaviour outside the cited files.
Amendment Supported/vote defaults do not prove activation
state on any network, and legacy (fix1571/fix1543-off) branches
are reported from source, not replayed. No RPC selector,
account_objects/account_info escrow rendering, or
invariant-check execution was traced; NoZeroEscrow is cited
as source only. Amounts, balances, reserves and times in the
harness are abstract integers, not drops or live values.
