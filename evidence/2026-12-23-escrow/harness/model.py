#!/usr/bin/env python3
"""Offline postfiatd escrow lifecycle model.

Pinned postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55.
Tx types (include/xrpl/protocol/detail/transactions.macro):
ttESCROW_CREATE 1 at :66-77 (Delegation::delegatable, uint256{}
feature field, noPriv; sfDestination/sfAmount soeREQUIRED, amount
soeMPTSupported; sfCondition/sfCancelAfter/sfFinishAfter/
sfDestinationTag soeOPTIONAL), ttESCROW_FINISH 2 at :80-90
(sfOwner/sfOfferSequence soeREQUIRED; sfFulfillment/sfCondition/
sfCredentialIDs soeOPTIONAL), ttESCROW_CANCEL 4 at :120-127
(sfOwner/sfOfferSequence soeREQUIRED, nothing optional).
Entry ltESCROW 0x0075 (ledger_entries.macro:347-363).
Keylet: include/xrpl/protocol/Indexes.h:234-236;
src/libxrpl/protocol/Indexes.cpp:74 namespace ESCROW='u',
:396-400 indexHash(ESCROW, src, seq).
Features (features.macro): IncludeKeyletFields :38 and
TokenEscrowV1 fix :40 and TokenEscrow :47, all Supported::yes
VoteBehavior::DefaultNo; Credentials :61 DefaultYes; MPTokensV1
:64 DefaultNo; fix1543 :121 and fix1571 :122 DefaultYes;
DepositAuth :124 DefaultYes; CryptoConditionsSuite :142
VoteBehavior::Obsolete. Escrow/CryptoConditions/fix1201/fix1523
are XRPL_RETIRE (:153-161 area). Generic preflight order:
src/xrpld/app/tx/detail/Transactor.h:410-435 (tx-type feature,
checkExtraFeatures, preflight1, specific preflight, preflight2,
preflightSigValidated), temDISABLED first.
Transactor: src/xrpld/app/tx/detail/Escrow.cpp (1449 lines;
create helpers :88-119, preflight :128-194, preclaim helpers
:204-361, preclaim :363-396, lock helpers :399-449, doApply
:451-613; checkCondition :617-633; finish checkExtraFeatures
:635-640, preflight :649-661, preflightSigValidated :663-693,
calculateBaseFee :695-706, preclaim helpers :716-771, preclaim
:773-806, unlock helpers :809-1028, doApply :1030-1224; cancel
preflight :1235-1239, preclaim helpers :1242-1297, preclaim
:1298-1323, doApply :1326-1447) and Escrow.h:27-107.
after(now, mark) is strict now > mark
(include/xrpl/ledger/View.h:1193-1199;
src/libxrpl/ledger/View.cpp:3955-3959).
Condition bounds: src/xrpld/conditions/Condition.h:34-52 (types
0-4, maxSerializedCondition=128); Fulfillment.h:41
maxSerializedFulfillment=256. Deposit-auth on finish:
src/libxrpl/ledger/CredentialHelpers.cpp:360-394
verifyDepositPreauth. Account-delete obligation:
DeleteAccount.cpp:197-226 nonObligationDeleter (ltESCROW absent,
default nullptr), :351-352 tecHAS_OBLIGATIONS. Invariant
NoZeroEscrow: InvariantCheck.cpp:359-447, InvariantCheck.h:423-426.
Codes: include/xrpl/protocol/TER.h (temMALFORMED=-299 :87,
sequence to temDISABLED=-273 :114; tefFAILURE=-199 :166 area,
tefBAD_LEDGER=-195, tefINTERNAL=-192; tesSUCCESS=0 :244; tec
values explicit :287-363).
Synthetic stdlib model only; it does not execute postfiatd code,
sign/apply a transaction, call RPC, or observe a ledger.
Accounts are labels; amounts/balances/reserves/times are plain
integers in abstract units; condition/fulfillment validity,
credential validity, directory success, freeze/auth state and
amendment states are inputs, not live-state claims. Keylet
hashing, condition deserialization/validation, transfer-rate
arithmetic (modelled as an input fee) and directory mechanics
are documented-only; the model reproduces branch order,
comparisons and state deltas stated in the source. Partial-
mutation flags mark where the source inserts/removes directory
entries before a later failure return; whether such a failure
commits is a transactor-framework question outside this model.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
MAX_MPT = 0x7FFF_FFFF_FFFF_FFFF

CONSTANTS = {
    "ttESCROW_CREATE": 1,
    "ttESCROW_FINISH": 2,
    "ttESCROW_CANCEL": 4,
    "ltESCROW": 0x0075,
    "namespace_escrow": "u",
    "max_serialized_condition": 128,
    "max_serialized_fulfillment": 256,
    "max_mpt_amount": MAX_MPT,
    "condition_types": ["preimageSha256", "prefixSha256",
                        "thresholdSha256", "rsaSha256",
                        "ed25519Sha256"],
}
EXPECTED_CONSTANTS_SHA256 = "6edc9cc0bc07f3f179008f00cd506678a21c883e53b6f6aff437323b32783f49"

CODES = {
    "temMALFORMED": -299, "temBAD_AMOUNT": -298,
    "temBAD_CURRENCY": -297, "temBAD_EXPIRATION": -296,
    "temINVALID_FLAG": -276, "temDISABLED": -273,
    "tefBAD_LEDGER": -195, "tefINTERNAL": -192, "tesSUCCESS": 0,
    "tecDIR_FULL": 121, "tecNO_DST": 124,
    "tecNO_LINE_INSUF_RESERVE": 126, "tecUNFUNDED": 129,
    "tecNO_ISSUER": 133, "tecNO_AUTH": 134, "tecNO_LINE": 135,
    "tecFROZEN": 137, "tecNO_TARGET": 138,
    "tecNO_PERMISSION": 139, "tecINSUFFICIENT_RESERVE": 141,
    "tecDST_TAG_NEEDED": 143, "tecINTERNAL": 144,
    "tecCRYPTOCONDITION_ERROR": 146, "tecEXPIRED": 148,
    "tecHAS_OBLIGATIONS": 151, "tecINSUFFICIENT_FUNDS": 159,
    "tecOBJECT_NOT_FOUND": 160, "tecLOCKED": 192,
    "tecBAD_CREDENTIALS": 193, "tecLIMIT_EXCEEDED": 195,
    "tecPRECISION_LOSS": 197,
}

CASES = []


def case(name, expected, actual):
    CASES.append({"case": name, "expected": expected,
                  "actual": actual, "pass": expected == actual})


def after(now, mark):
    # View.cpp:3955-3959 strict.
    return now > mark


def create_preflight(kind="xrp", amount=100, native=False,
                     token_escrow=True, mpt_v1=True,
                     bad_currency=False, cancel_after=None,
                     finish_after=200, condition=None,
                     condition_valid=True, fix1571=True,
                     suite=False):
    # Escrow.cpp:128-194. condition is a type name or None.
    if kind != "xrp":
        if not token_escrow:
            return "temBAD_AMOUNT"
        if kind == "issue":
            if native or amount <= 0:
                return "temBAD_AMOUNT"
            if bad_currency:
                return "temBAD_CURRENCY"
        else:  # mpt
            if not mpt_v1:
                return "temDISABLED"
            if native or amount > MAX_MPT or amount <= 0:
                return "temBAD_AMOUNT"
    elif amount <= 0:
        return "temBAD_AMOUNT"
    if cancel_after is None and finish_after is None:
        return "temBAD_EXPIRATION"
    if (cancel_after is not None and finish_after is not None
            and cancel_after <= finish_after):
        return "temBAD_EXPIRATION"
    if fix1571 and finish_after is None and condition is None:
        return "temMALFORMED"
    if condition is not None:
        if not condition_valid:
            return "temMALFORMED"
        if condition != "preimageSha256" and not suite:
            return "temDISABLED"
    return "tesSUCCESS"


def issue_create_preclaim(issuer="zzz", account="src", dest="dst",
                          issuer_exists=True, locking=True,
                          line=True, balance_sign=1,
                          auth_account="tesSUCCESS",
                          auth_dest="tesSUCCESS",
                          frozen_account=False, frozen_dest=False,
                          spendable=1000, amount=100, can_add=True):
    # Escrow.cpp:204-280. Address order modelled by label order.
    if issuer == account:
        return "tecNO_PERMISSION"
    if not issuer_exists:
        return "tecNO_ISSUER"
    if not locking:
        return "tecNO_PERMISSION"
    if not line:
        return "tecNO_LINE"
    if balance_sign > 0 and issuer < account:
        return "tecNO_PERMISSION"
    if balance_sign < 0 and issuer > account:
        return "tecNO_PERMISSION"
    if auth_account != "tesSUCCESS":
        return auth_account
    if auth_dest != "tesSUCCESS":
        return auth_dest
    if frozen_account or frozen_dest:
        return "tecFROZEN"
    if spendable <= 0 or spendable < amount:
        return "tecINSUFFICIENT_FUNDS"
    if not can_add:
        return "tecPRECISION_LOSS"
    return "tesSUCCESS"


def mpt_create_preclaim(issuer="iss", account="src",
                        issuance=True, can_escrow=True,
                        issuer_match=True, token_held=True,
                        auth_account="tesSUCCESS",
                        auth_dest="tesSUCCESS",
                        frozen_account=False, frozen_dest=False,
                        can_transfer="tesSUCCESS",
                        spendable=1000, amount=100):
    # Escrow.cpp:282-361.
    if issuer == account:
        return "tecNO_PERMISSION"
    if not issuance:
        return "tecOBJECT_NOT_FOUND"
    if not can_escrow:
        return "tecNO_PERMISSION"
    if not issuer_match:
        return "tecNO_PERMISSION"
    if not token_held:
        return "tecOBJECT_NOT_FOUND"
    if auth_account != "tesSUCCESS":
        return auth_account
    if auth_dest != "tesSUCCESS":
        return auth_dest
    if frozen_account or frozen_dest:
        return "tecLOCKED"
    if can_transfer != "tesSUCCESS":
        return can_transfer
    if spendable <= 0 or spendable < amount:
        return "tecINSUFFICIENT_FUNDS"
    return "tesSUCCESS"


def create_preclaim(dest_exists=True, pseudo=False, kind="xrp",
                    token_escrow=True, helper="tesSUCCESS"):
    # Escrow.cpp:363-397.
    if not dest_exists:
        return "tecNO_DST"
    if pseudo:
        return "tecNO_PERMISSION"
    if kind != "xrp":
        if not token_escrow:
            return "temDISABLED"
        if helper != "tesSUCCESS":
            return helper
    return "tesSUCCESS"


def create_apply(now=100, cancel_after=None, finish_after=200,
                 fix1571=True, sle=True, balance=10000,
                 reserve_next=1000, kind="xrp", amount=100,
                 dest_exists=True, require_tag=False,
                 dest_tag=False, deposit_auth=True,
                 disallow_xrp=False, owner_dir=True,
                 dest_dir=True, issuer_dir=True,
                 self_send=False, issuer_is_party=False,
                 lock_result="tesSUCCESS", keylet_fields=True,
                 transfer_rate_parity=True, token_escrow=True):
    # Escrow.cpp:451-615. Returns [code, owner_delta,
    # entry_inserted, nodes, sequence_stored, rate_stored].
    if fix1571:
        if cancel_after is not None and after(now, cancel_after):
            return ["tecNO_PERMISSION", 0, False, [], False, False]
        if finish_after is not None and after(now, finish_after):
            return ["tecNO_PERMISSION", 0, False, [], False, False]
    else:
        if cancel_after is not None and now >= cancel_after:
            return ["tecNO_PERMISSION", 0, False, [], False, False]
        if finish_after is not None and now >= finish_after:
            return ["tecNO_PERMISSION", 0, False, [], False, False]
    if not sle:
        return ["tefINTERNAL", 0, False, [], False, False]
    if balance < reserve_next:
        return ["tecINSUFFICIENT_RESERVE", 0, False, [], False,
                False]
    if kind == "xrp" and balance < reserve_next + amount:
        return ["tecUNFUNDED", 0, False, [], False, False]
    if not dest_exists:
        return ["tecNO_DST", 0, False, [], False, False]
    if require_tag and not dest_tag:
        return ["tecDST_TAG_NEEDED", 0, False, [], False, False]
    if not deposit_auth and disallow_xrp:
        return ["tecNO_TARGET", 0, False, [], False, False]
    seq = bool(keylet_fields)
    rate = bool(token_escrow and kind != "xrp"
                and not transfer_rate_parity)
    nodes = []
    if not owner_dir:
        return ["tecDIR_FULL", 0, True, nodes, seq, rate]
    nodes.append("owner")
    if not self_send:
        if not dest_dir:
            return ["tecDIR_FULL", 0, True, nodes, seq, rate]
        nodes.append("destination")
    if kind == "issue" and not issuer_is_party:
        if not issuer_dir:
            return ["tecDIR_FULL", 0, True, nodes, seq, rate]
        nodes.append("issuer")
    if kind != "xrp" and lock_result != "tesSUCCESS":
        return [lock_result, 0, True, nodes, seq, rate]
    return ["tesSUCCESS", 1, True, nodes, seq, rate]


def finish_gate(credential_ids=False, credentials=True):
    # Transactor.h:410-435 + Escrow.cpp:635-640.
    if credential_ids and not credentials:
        return "temDISABLED"
    return "tesSUCCESS"


def finish_preflight(condition=False, fulfillment=False):
    # Escrow.cpp:649-661.
    if condition != fulfillment:
        return "temMALFORMED"
    return "tesSUCCESS"


def finish_fee(base=10, fulfillment_size=None):
    # Escrow.cpp:695-707 (Transactor base modelled as `base`).
    extra = 0
    if fulfillment_size is not None:
        extra = base * (32 + fulfillment_size // 16)
    return base + extra


def finish_preclaim(credentials=True, cred_valid="tesSUCCESS",
                    token_escrow=True, escrow_exists=True,
                    kind="xrp", helper="tesSUCCESS"):
    # Escrow.cpp:773-807.
    if credentials and cred_valid != "tesSUCCESS":
        return cred_valid
    if token_escrow:
        if not escrow_exists:
            return "tecNO_TARGET"
        if kind != "xrp" and helper != "tesSUCCESS":
            return helper
    return "tesSUCCESS"


def finish_token_helper(kind="issue", issuer="iss", dest="dst",
                        auth_dest="tesSUCCESS", deep_frozen=False,
                        issuance=True, frozen=False):
    # Escrow.cpp:716-771.
    if issuer == dest:
        return "tesSUCCESS"
    if kind == "mpt" and not issuance:
        return "tecOBJECT_NOT_FOUND"
    if auth_dest != "tesSUCCESS":
        return auth_dest
    if kind == "issue" and deep_frozen:
        return "tecFROZEN"
    if kind == "mpt" and frozen:
        return "tecLOCKED"
    return "tesSUCCESS"


def finish_apply(exists=True, token_escrow=True, now=250,
                 finish_after=200, cancel_after=300, fix1571=True,
                 fulfillment_valid=True, entry_condition="C",
                 tx_condition="C", dest_exists=True,
                 deposit_auth=True, verify="tesSUCCESS",
                 owner_dir_remove=True, dest_dir_remove=True,
                 kind="xrp", unlock="tesSUCCESS",
                 issuer_dir_remove=True, amount=100,
                 finisher="anyone", dest="dst", owner="src"):
    # Escrow.cpp:1030-1225. Returns [code, owner_delta,
    # dest_credit, erased, dirs_removed_before_failure].
    if not exists:
        return ["tecINTERNAL" if token_escrow else "tecNO_TARGET",
                0, 0, False, []]
    if fix1571:
        if finish_after is not None and not after(now, finish_after):
            return ["tecNO_PERMISSION", 0, 0, False, []]
        if cancel_after is not None and after(now, cancel_after):
            return ["tecNO_PERMISSION", 0, 0, False, []]
    else:
        if finish_after is not None and now <= finish_after:
            return ["tecNO_PERMISSION", 0, 0, False, []]
        if cancel_after is not None and now <= cancel_after:
            return ["tecNO_PERMISSION", 0, 0, False, []]
    if tx_condition is not None and not fulfillment_valid:
        return ["tecCRYPTOCONDITION_ERROR", 0, 0, False, []]
    if entry_condition is None and tx_condition is not None:
        return ["tecCRYPTOCONDITION_ERROR", 0, 0, False, []]
    if entry_condition is not None and entry_condition != tx_condition:
        return ["tecCRYPTOCONDITION_ERROR", 0, 0, False, []]
    if not dest_exists:
        return ["tecNO_DST", 0, 0, False, []]
    if deposit_auth and verify != "tesSUCCESS":
        return [verify, 0, 0, False, []]
    removed = []
    if not owner_dir_remove:
        return ["tefBAD_LEDGER", 0, 0, False, removed]
    removed.append("owner")
    if not dest_dir_remove:
        return ["tefBAD_LEDGER", 0, 0, False, removed]
    removed.append("destination")
    if kind != "xrp":
        if not token_escrow:
            return ["temDISABLED", 0, 0, False, removed]
        if unlock != "tesSUCCESS":
            return [unlock, 0, 0, False, removed]
        if not issuer_dir_remove:
            return ["tefBAD_LEDGER", 0, 0, False, removed]
        removed.append("issuer")
    return ["tesSUCCESS", -1, amount, True, removed]


def cancel_preclaim(token_escrow=True, escrow_exists=True,
                    kind="xrp", helper="tesSUCCESS"):
    # Escrow.cpp:1298-1324.
    if token_escrow:
        if not escrow_exists:
            return "tecNO_TARGET"
        if kind != "xrp" and helper != "tesSUCCESS":
            return helper
    return "tesSUCCESS"


def cancel_token_helper(kind="issue", issuer="iss", account="src",
                        auth="tesSUCCESS", issuance=True):
    # Escrow.cpp:1242-1297.
    if issuer == account:
        return "tecINTERNAL"
    if kind == "mpt" and not issuance:
        return "tecOBJECT_NOT_FOUND"
    if auth != "tesSUCCESS":
        return auth
    return "tesSUCCESS"


def cancel_apply(exists=True, token_escrow=True, now=350,
                 cancel_after=300, fix1571=True,
                 owner_dir_remove=True, dest_dir_remove=True,
                 kind="xrp", unlock="tesSUCCESS",
                 issuer_dir_remove=True, amount=100,
                 caller="anyone", owner="src"):
    # Escrow.cpp:1326-1447. Refund always to entry sfAccount.
    if not exists:
        return ["tecINTERNAL" if token_escrow else "tecNO_TARGET",
                0, 0, None, False, []]
    if fix1571:
        if cancel_after is None:
            return ["tecNO_PERMISSION", 0, 0, None, False, []]
        if not after(now, cancel_after):
            return ["tecNO_PERMISSION", 0, 0, None, False, []]
    else:
        if cancel_after is None or now <= cancel_after:
            return ["tecNO_PERMISSION", 0, 0, None, False, []]
    removed = []
    if not owner_dir_remove:
        return ["tefBAD_LEDGER", 0, 0, None, False, removed]
    removed.append("owner")
    if not dest_dir_remove:
        return ["tefBAD_LEDGER", 0, 0, None, False, removed]
    removed.append("destination")
    if kind != "xrp":
        if not token_escrow:
            return ["temDISABLED", 0, 0, None, False, removed]
        if unlock != "tesSUCCESS":
            return [unlock, 0, 0, None, False, removed]
        if not issuer_dir_remove:
            return ["tefBAD_LEDGER", 0, 0, None, False, removed]
        removed.append("issuer")
    return ["tesSUCCESS", -1, amount, owner, True, removed]


def unlock_issue(issuer="iss", sender="src", receiver="dst",
                 line_exists=True, create_asset=False,
                 reserve_ok=True, limit_ok=True, fee=0,
                 amount=100):
    # Escrow.cpp:823-954 simplified; fee is the transfer-fee input.
    if issuer == sender:
        return ["tecINTERNAL", 0]
    if issuer == receiver:
        return ["tesSUCCESS", 0]
    if not line_exists and create_asset:
        if not reserve_ok:
            return ["tecNO_LINE_INSUF_RESERVE", 0]
        line_exists = True
    if not line_exists:
        return ["tecNO_LINE", 0]
    final = amount - fee
    if not create_asset and not limit_ok:
        return ["tecLIMIT_EXCEEDED", 0]
    return ["tesSUCCESS", final]


def unlock_mpt(issuer="iss", sender="src", receiver="dst",
               token_exists=True, create_asset=False,
               reserve_ok=True, fee=0, amount=100, fix_v1=True):
    # Escrow.cpp:956-1029. Returns [code, final, locked_debit,
    # owner_delta].
    owner_delta = 0
    if not token_exists and create_asset and issuer != receiver:
        if not reserve_ok:
            return ["tecINSUFFICIENT_RESERVE", 0, 0, 0]
        token_exists = True
        owner_delta = 1
    if not token_exists and issuer != receiver:
        return ["tecNO_PERMISSION", 0, 0, 0]
    final = amount - fee
    debit = amount if fix_v1 else final
    return ["tesSUCCESS", final, debit, owner_delta]


def lock_helper(issuer="iss", sender="src", credit="tesSUCCESS"):
    # Escrow.cpp:408-450.
    if issuer == sender:
        return "tecINTERNAL"
    return credit


def invariant_bad(kind="xrp", amount=100, bad_currency=False):
    # InvariantCheck.cpp:359-447 (INITIAL_XRP bound documented).
    if kind == "xrp":
        return amount <= 0
    if kind == "issue":
        return amount <= 0 or bad_currency
    return amount <= 0 or amount > MAX_MPT


NON_OBLIGATION = {"ltOFFER", "ltSIGNER_LIST", "ltTICKET",
                  "ltDEPOSIT_PREAUTH", "ltNFTOKEN_OFFER", "ltDID",
                  "ltORACLE", "ltCREDENTIAL", "ltDELEGATE"}


def main():
    case("constants_and_types",
         [1, 2, 4, 0x0075, "u", 128, 256],
         [CONSTANTS["ttESCROW_CREATE"],
          CONSTANTS["ttESCROW_FINISH"],
          CONSTANTS["ttESCROW_CANCEL"], CONSTANTS["ltESCROW"],
          CONSTANTS["namespace_escrow"],
          CONSTANTS["max_serialized_condition"],
          CONSTANTS["max_serialized_fulfillment"]])
    case("generic_gate_order_finish_credentials",
         ["temDISABLED", "tesSUCCESS", "tesSUCCESS"],
         [finish_gate(credential_ids=True, credentials=False),
          finish_gate(credential_ids=True, credentials=True),
          finish_gate(credential_ids=False, credentials=False)])
    case("create_preflight_xrp_amount",
         ["temBAD_AMOUNT", "temBAD_AMOUNT", "tesSUCCESS"],
         [create_preflight(amount=0),
          create_preflight(amount=-5),
          create_preflight(amount=1)])
    case("create_preflight_token_gate_before_times",
         ["temBAD_AMOUNT", "temBAD_AMOUNT"],
         [create_preflight(kind="issue", token_escrow=False),
          create_preflight(kind="issue", token_escrow=False,
                           finish_after=None, cancel_after=None)])
    case("create_preflight_issue_helper",
         ["temBAD_AMOUNT", "temBAD_AMOUNT", "temBAD_CURRENCY",
          "tesSUCCESS"],
         [create_preflight(kind="issue", native=True),
          create_preflight(kind="issue", amount=0,
                           bad_currency=True),
          create_preflight(kind="issue", bad_currency=True),
          create_preflight(kind="issue")])
    case("create_preflight_mpt_helper",
         ["temDISABLED", "temBAD_AMOUNT", "temBAD_AMOUNT",
          "tesSUCCESS"],
         [create_preflight(kind="mpt", mpt_v1=False, amount=0),
          create_preflight(kind="mpt", amount=MAX_MPT + 1),
          create_preflight(kind="mpt", amount=0),
          create_preflight(kind="mpt", amount=MAX_MPT)])
    case("create_preflight_times_absent_and_order",
         ["temBAD_EXPIRATION", "temBAD_EXPIRATION",
          "temBAD_EXPIRATION", "tesSUCCESS", "tesSUCCESS"],
         [create_preflight(finish_after=None, cancel_after=None),
          create_preflight(finish_after=200, cancel_after=199),
          create_preflight(finish_after=200, cancel_after=200),
          create_preflight(finish_after=200, cancel_after=201),
          create_preflight(finish_after=None, cancel_after=300,
                           condition="preimageSha256")])
    case("create_preflight_fix1571_condition_requirement",
         ["temMALFORMED", "tesSUCCESS", "tesSUCCESS",
          "tesSUCCESS"],
         [create_preflight(finish_after=None, cancel_after=300),
          create_preflight(finish_after=None, cancel_after=300,
                           condition="preimageSha256"),
          create_preflight(finish_after=None, cancel_after=300,
                           fix1571=False),
          create_preflight(finish_after=200, cancel_after=None)])
    case("create_preflight_condition_and_suite",
         ["temMALFORMED", "temDISABLED", "tesSUCCESS",
          "tesSUCCESS", "temBAD_EXPIRATION"],
         [create_preflight(condition="preimageSha256",
                           condition_valid=False),
          create_preflight(condition="prefixSha256"),
          create_preflight(condition="prefixSha256", suite=True),
          create_preflight(condition="preimageSha256"),
          create_preflight(condition="preimageSha256",
                           condition_valid=False,
                           finish_after=None, cancel_after=None)])
    case("create_preclaim_dest_pseudo_token",
         ["tecNO_DST", "tecNO_PERMISSION", "temDISABLED",
          "tecNO_LINE", "tesSUCCESS"],
         [create_preclaim(dest_exists=False, pseudo=True),
          create_preclaim(pseudo=True, kind="issue",
                          token_escrow=False),
          create_preclaim(kind="issue", token_escrow=False),
          create_preclaim(kind="issue", helper="tecNO_LINE"),
          create_preclaim(kind="xrp", token_escrow=False)])
    case("create_preclaim_issue_helper_order",
         ["tecNO_PERMISSION", "tecNO_ISSUER", "tecNO_PERMISSION",
          "tecNO_LINE", "tecNO_AUTH", "tecNO_AUTH", "tecFROZEN",
          "tecFROZEN", "tecINSUFFICIENT_FUNDS",
          "tecPRECISION_LOSS", "tesSUCCESS"],
         [issue_create_preclaim(issuer="src"),
          issue_create_preclaim(issuer_exists=False, locking=False),
          issue_create_preclaim(locking=False, line=False),
          issue_create_preclaim(line=False),
          issue_create_preclaim(auth_account="tecNO_AUTH"),
          issue_create_preclaim(auth_dest="tecNO_AUTH",
                                 frozen_account=True),
          issue_create_preclaim(frozen_account=True),
          issue_create_preclaim(frozen_dest=True, spendable=0),
          issue_create_preclaim(spendable=99),
          issue_create_preclaim(can_add=False),
          issue_create_preclaim()])
    case("create_preclaim_mpt_helper_order",
         ["tecNO_PERMISSION", "tecOBJECT_NOT_FOUND",
          "tecNO_PERMISSION", "tecOBJECT_NOT_FOUND", "tecNO_AUTH",
          "tecLOCKED", "tecNO_AUTH",
          "tecINSUFFICIENT_FUNDS", "tesSUCCESS"],
         [mpt_create_preclaim(issuer="src"),
          mpt_create_preclaim(issuance=False, can_escrow=False),
          mpt_create_preclaim(can_escrow=False, token_held=False),
          mpt_create_preclaim(token_held=False),
          mpt_create_preclaim(auth_dest="tecNO_AUTH",
                              frozen_account=True),
          mpt_create_preclaim(frozen_dest=True),
          mpt_create_preclaim(can_transfer="tecNO_AUTH"),
          mpt_create_preclaim(spendable=0),
          mpt_create_preclaim()])
    case("create_apply_time_gates_fix1571",
         ["tecNO_PERMISSION", "tecNO_PERMISSION", "tesSUCCESS",
          "tecNO_PERMISSION"],
         [create_apply(now=301, cancel_after=300,
                       finish_after=200)[0],
          create_apply(now=201, finish_after=200)[0],
          create_apply(now=200, finish_after=200)[0],
          create_apply(now=400, cancel_after=300,
                       finish_after=200)[0]])
    case("create_apply_time_gates_legacy_equality",
         ["tecNO_PERMISSION", "tecNO_PERMISSION", "tesSUCCESS"],
         [create_apply(now=200, finish_after=200,
                       fix1571=False)[0],
          create_apply(now=300, cancel_after=300,
                       finish_after=200, fix1571=False)[0],
          create_apply(now=199, finish_after=200,
                       fix1571=False)[0]])
    case("create_apply_reserve_and_unfunded_equality",
         ["tecINSUFFICIENT_RESERVE", "tecUNFUNDED", "tesSUCCESS",
          "tesSUCCESS"],
         [create_apply(balance=999)[0],
          create_apply(balance=1099)[0],
          create_apply(balance=1100)[0],
          create_apply(balance=1000, kind="issue")[0]])
    case("create_apply_dest_tag_disallow",
         ["tecNO_DST", "tecDST_TAG_NEEDED", "tecNO_TARGET",
          "tesSUCCESS", "tesSUCCESS"],
         [create_apply(dest_exists=False, require_tag=True)[0],
          create_apply(require_tag=True)[0],
          create_apply(deposit_auth=False, disallow_xrp=True)[0],
          create_apply(deposit_auth=True, disallow_xrp=True)[0],
          create_apply(require_tag=True, dest_tag=True)[0]])
    case("create_apply_dir_full_partial",
         [["tecDIR_FULL", True, []],
          ["tecDIR_FULL", True, ["owner"]],
          ["tecDIR_FULL", True, ["owner", "destination"]]],
         [[r[0], r[2], r[3]] for r in
          [create_apply(owner_dir=False),
           create_apply(dest_dir=False),
           create_apply(kind="issue", issuer_dir=False)]])
    case("create_apply_success_nodes_and_fields",
         [["tesSUCCESS", 1, ["owner", "destination"], True, False],
          ["tesSUCCESS", 1, ["owner"], True, False],
          ["tesSUCCESS", 1, ["owner", "destination", "issuer"],
           False, True],
          ["tesSUCCESS", 1, ["owner", "destination"], True, False]],
         [[r[0], r[1], r[3], r[4], r[5]] for r in
          [create_apply(),
           create_apply(self_send=True),
           create_apply(kind="issue", keylet_fields=False,
                        transfer_rate_parity=False),
           create_apply(kind="mpt",
                        transfer_rate_parity=True)]])
    case("finish_preflight_condition_fulfillment_pairing",
         ["temMALFORMED", "temMALFORMED", "tesSUCCESS",
          "tesSUCCESS"],
         [finish_preflight(condition=True),
          finish_preflight(fulfillment=True),
          finish_preflight(condition=True, fulfillment=True),
          finish_preflight()])
    case("finish_fee_fulfillment_size",
         [10, 330, 340, 650],
         [finish_fee(), finish_fee(fulfillment_size=0),
          finish_fee(fulfillment_size=16),
          finish_fee(fulfillment_size=512)])
    case("finish_preclaim_credentials_first",
         ["tecBAD_CREDENTIALS", "tecNO_TARGET", "tesSUCCESS",
          "tesSUCCESS"],
         [finish_preclaim(cred_valid="tecBAD_CREDENTIALS",
                          escrow_exists=False),
          finish_preclaim(escrow_exists=False),
          finish_preclaim(token_escrow=False, escrow_exists=False),
          finish_preclaim(credentials=False,
                          cred_valid="tecBAD_CREDENTIALS")])
    case("finish_preclaim_token_helpers",
         ["tesSUCCESS", "tecNO_AUTH", "tecFROZEN",
          "tecOBJECT_NOT_FOUND", "tecLOCKED", "tesSUCCESS"],
         [finish_token_helper(issuer="dst", auth_dest="tecNO_AUTH",
                              deep_frozen=True),
          finish_token_helper(auth_dest="tecNO_AUTH",
                              deep_frozen=True),
          finish_token_helper(deep_frozen=True),
          finish_token_helper(kind="mpt", issuance=False),
          finish_token_helper(kind="mpt", frozen=True),
          finish_token_helper(kind="mpt")])
    case("finish_apply_missing_and_timing",
         ["tecINTERNAL", "tecNO_TARGET", "tecNO_PERMISSION",
          "tecNO_PERMISSION", "tecNO_PERMISSION", "tesSUCCESS",
          "tesSUCCESS"],
         [finish_apply(exists=False)[0],
          finish_apply(exists=False, token_escrow=False)[0],
          finish_apply(now=199)[0],
          finish_apply(now=200)[0],
          finish_apply(now=301)[0],
          finish_apply(now=300)[0],
          finish_apply(now=201)[0]])
    case("finish_apply_timing_legacy_inverted_cancel",
         ["tecNO_PERMISSION", "tecNO_PERMISSION", "tesSUCCESS"],
         [finish_apply(now=250, fix1571=False)[0],
          finish_apply(now=200, fix1571=False)[0],
          finish_apply(now=301, cancel_after=300,
                       fix1571=False)[0]])
    case("finish_apply_condition_checks",
         ["tecCRYPTOCONDITION_ERROR",
          "tecCRYPTOCONDITION_ERROR",
          "tecCRYPTOCONDITION_ERROR",
          "tecCRYPTOCONDITION_ERROR", "tesSUCCESS",
          "tesSUCCESS"],
         [finish_apply(fulfillment_valid=False)[0],
          finish_apply(entry_condition=None)[0],
          finish_apply(tx_condition="D")[0],
          finish_apply(tx_condition=None)[0],
          finish_apply()[0],
          finish_apply(entry_condition=None,
                       tx_condition=None)[0]])
    case("finish_apply_dest_and_deposit_auth",
         ["tecNO_DST", "tecEXPIRED", "tecNO_PERMISSION",
          "tesSUCCESS"],
         [finish_apply(dest_exists=False,
                       verify="tecNO_PERMISSION")[0],
          finish_apply(verify="tecEXPIRED")[0],
          finish_apply(verify="tecNO_PERMISSION")[0],
          finish_apply(deposit_auth=False,
                       verify="tecNO_PERMISSION")[0]])
    case("finish_apply_dir_remove_and_token_partial",
         [["tefBAD_LEDGER", []],
          ["tefBAD_LEDGER", ["owner"]],
          ["temDISABLED", ["owner", "destination"]],
          ["tecNO_LINE", ["owner", "destination"]],
          ["tefBAD_LEDGER", ["owner", "destination"]]],
         [[r[0], r[4]] for r in
          [finish_apply(owner_dir_remove=False),
           finish_apply(dest_dir_remove=False),
           finish_apply(kind="issue", token_escrow=False),
           finish_apply(kind="issue", unlock="tecNO_LINE"),
           finish_apply(kind="issue", issuer_dir_remove=False)]])
    case("finish_apply_success_anyone_releases",
         ["tesSUCCESS", -1, 100, True],
         finish_apply(finisher="third-party")[:4])
    case("cancel_preflight_and_preclaim",
         ["tesSUCCESS", "tecNO_TARGET", "tesSUCCESS",
          "tecINTERNAL", "tecOBJECT_NOT_FOUND", "tecNO_AUTH"],
         ["tesSUCCESS",
          cancel_preclaim(escrow_exists=False),
          cancel_preclaim(token_escrow=False, escrow_exists=False),
          cancel_token_helper(issuer="src"),
          cancel_token_helper(kind="mpt", issuance=False),
          cancel_token_helper(auth="tecNO_AUTH")])
    case("cancel_apply_timing",
         ["tecNO_PERMISSION", "tecNO_PERMISSION",
          "tecNO_PERMISSION", "tesSUCCESS", "tecINTERNAL",
          "tecNO_TARGET"],
         [cancel_apply(cancel_after=None)[0],
          cancel_apply(now=299)[0],
          cancel_apply(now=300)[0],
          cancel_apply(now=301)[0],
          cancel_apply(exists=False)[0],
          cancel_apply(exists=False, token_escrow=False)[0]])
    case("cancel_apply_anyone_refunds_owner",
         ["tesSUCCESS", -1, 100, "src", True],
         cancel_apply(caller="third-party")[:5])
    case("cancel_apply_dir_and_token_partial",
         [["tefBAD_LEDGER", []],
          ["temDISABLED", ["owner", "destination"]],
          ["tecNO_PERMISSION", ["owner", "destination"]]],
         [[r[0], r[5]] for r in
          [cancel_apply(owner_dir_remove=False),
           cancel_apply(kind="mpt", token_escrow=False),
           cancel_apply(kind="mpt", unlock="tecNO_PERMISSION")]])
    case("unlock_issue_helper",
         [["tecINTERNAL", 0], ["tesSUCCESS", 0],
          ["tecNO_LINE_INSUF_RESERVE", 0], ["tecNO_LINE", 0],
          ["tecLIMIT_EXCEEDED", 0], ["tesSUCCESS", 97],
          ["tesSUCCESS", 100]],
         [unlock_issue(issuer="src"),
          unlock_issue(issuer="dst", line_exists=False),
          unlock_issue(line_exists=False, create_asset=True,
                       reserve_ok=False),
          unlock_issue(line_exists=False),
          unlock_issue(limit_ok=False),
          unlock_issue(fee=3),
          unlock_issue(create_asset=True, limit_ok=False)])
    case("unlock_mpt_helper_fix_v1",
         [["tecINSUFFICIENT_RESERVE", 0, 0, 0],
          ["tecNO_PERMISSION", 0, 0, 0],
          ["tesSUCCESS", 97, 100, 1],
          ["tesSUCCESS", 97, 97, 0]],
         [unlock_mpt(token_exists=False, create_asset=True,
                     reserve_ok=False),
          unlock_mpt(token_exists=False),
          unlock_mpt(token_exists=False, create_asset=True,
                     fee=3),
          unlock_mpt(fee=3, fix_v1=False)])
    case("lock_helpers_issuer_is_sender",
         ["tecINTERNAL", "tesSUCCESS", "tecFROZEN"],
         [lock_helper(issuer="src"),
          lock_helper(),
          lock_helper(credit="tecFROZEN")])
    case("keylet_namespace_and_inputs",
         [True, True, True],
         [CONSTANTS["namespace_escrow"] == "u",
          ("src", 7) != ("src", 8),
          ("src", 7) != ("dst", 7)])
    case("account_delete_obligation",
         ["tecHAS_OBLIGATIONS", "deletable", "tecHAS_OBLIGATIONS"],
         ["tecHAS_OBLIGATIONS" if "ltESCROW" not in NON_OBLIGATION
          else "deletable",
          "deletable" if "ltDEPOSIT_PREAUTH" in NON_OBLIGATION
          else "tecHAS_OBLIGATIONS",
          "tecHAS_OBLIGATIONS" if "ltPAYCHAN" not in NON_OBLIGATION
          else "deletable"])
    case("invariant_no_zero_escrow",
         [True, True, False, True, True, False],
         [invariant_bad(amount=0), invariant_bad(amount=-1),
          invariant_bad(amount=1),
          invariant_bad(kind="issue", bad_currency=True),
          invariant_bad(kind="mpt", amount=MAX_MPT + 1),
          invariant_bad(kind="mpt", amount=MAX_MPT)])
    case("lifecycle_create_finish",
         [["tesSUCCESS", 1], ["tecNO_PERMISSION", 0],
          ["tesSUCCESS", -1, 100, True]],
         [create_apply()[:2],
          finish_apply(now=200)[:2],
          finish_apply(now=250)[:4]])
    case("lifecycle_create_cancel",
         [["tesSUCCESS", 1], ["tecNO_PERMISSION", 0],
          ["tesSUCCESS", -1, 100, "src", True]],
         [create_apply(cancel_after=300)[:2],
          cancel_apply(now=300)[:2],
          cancel_apply(now=301)[:5]])
    case("lifecycle_expired_finish_then_cancel",
         ["tecNO_PERMISSION", "tesSUCCESS"],
         [finish_apply(now=301)[0], cancel_apply(now=301)[0]])
    case("exact_result_codes",
         [-299, -298, -297, -296, -276, -273, -195, -192, 0,
          121, 124, 126, 129, 133, 134, 135, 137, 138, 139, 141,
          143, 144, 146, 148, 151, 159, 160, 192, 193, 195, 197],
         [CODES[k] for k in
          ["temMALFORMED", "temBAD_AMOUNT", "temBAD_CURRENCY",
           "temBAD_EXPIRATION", "temINVALID_FLAG", "temDISABLED",
           "tefBAD_LEDGER", "tefINTERNAL", "tesSUCCESS",
           "tecDIR_FULL", "tecNO_DST", "tecNO_LINE_INSUF_RESERVE",
           "tecUNFUNDED", "tecNO_ISSUER", "tecNO_AUTH",
           "tecNO_LINE", "tecFROZEN", "tecNO_TARGET",
           "tecNO_PERMISSION", "tecINSUFFICIENT_RESERVE",
           "tecDST_TAG_NEEDED", "tecINTERNAL",
           "tecCRYPTOCONDITION_ERROR", "tecEXPIRED",
           "tecHAS_OBLIGATIONS", "tecINSUFFICIENT_FUNDS",
           "tecOBJECT_NOT_FOUND", "tecLOCKED",
           "tecBAD_CREDENTIALS", "tecLIMIT_EXCEEDED",
           "tecPRECISION_LOSS"]])
    digest = hashlib.sha256(json.dumps(
        CONSTANTS, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    case("constants_canonical_sha256_full",
         EXPECTED_CONSTANTS_SHA256, digest)
    overall = all(c["pass"] for c in CASES)
    print(json.dumps({"cases": CASES,
                      "constants_canonical_sha256": digest,
                      "overall_pass": overall, "pinned_commit": PIN},
                     indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if overall else 'FAIL'}: "
          f"{sum(c['pass'] for c in CASES)}/{len(CASES)} cases passed",
          file=sys.stderr)
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
