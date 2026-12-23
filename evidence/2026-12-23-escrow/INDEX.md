# Claim index — escrow lifecycle

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, macros
`include/xrpl/protocol/detail/`, helpers as cited.

| Claim | Citation; harness case | Status |
|---|---|---|
| Tx types 1/2/4, fields, delegatable, uint256{} feature (S1) | transactions.macro:66-77,80-90,120-127; constants_and_types | documented-only |
| Entry ltESCROW 0x0075 required/optional (S1) | ledger_entries.macro:347-363; constants_and_types | documented-only |
| Keylet namespace 'u', inputs (creator, seq) only (S1) | Indexes.h:234-236; Indexes.cpp:74,396-400; Escrow.cpp:529-531; keylet_namespace_and_inputs | verified |
| Feature defaults TokenEscrow/TokenEscrowV1/fix1571/fix1543/DepositAuth/Credentials/CryptoConditionsSuite (S1) | features.macro:38,40,47,61,64,121,122,124,142; constants_and_types | documented-only |
| Generic gate order; finish CredentialIDs needs featureCredentials (S1,S5) | Transactor.h:410-435; Escrow.cpp:635-640; generic_gate_order_finish_credentials | verified |
| Flags mask fix1543 tfUniversalMask vs allow-any (S1) | Escrow.cpp:121-126,642-647,1228-1233; constants_and_types | documented-only |
| after() strict now > mark (S1) | View.h:1193-1199; View.cpp:3955-3959; finish_apply_missing_and_timing | verified |
| Condition types/bounds 128, fulfillment 256 (S1) | Condition.h:34-52; Fulfillment.h:41; constants_and_types | documented-only |
| Create preflight XRP zero/negative temBAD_AMOUNT (S2) | Escrow.cpp:145-149; create_preflight_xrp_amount | verified |
| Create non-XRP TokenEscrow off temBAD_AMOUNT before times (S2) | Escrow.cpp:132-135; create_preflight_token_gate_before_times | verified |
| Create Issue helper native/zero before bad currency (S2) | Escrow.cpp:92-104; create_preflight_issue_helper | verified |
| Create MPT helper MPTokensV1 temDISABLED first, max bound (S2) | Escrow.cpp:106-119; Protocol.h:257; create_preflight_mpt_helper | verified |
| Both times absent / CancelAfter<=FinishAfter temBAD_EXPIRATION (S2) | Escrow.cpp:151-159; create_preflight_times_absent_and_order | verified |
| fix1571 cancel-only without condition temMALFORMED (S2) | Escrow.cpp:161-169; create_preflight_fix1571_condition_requirement | verified |
| Condition deserialize temMALFORMED, non-preimage suite temDISABLED (S2) | Escrow.cpp:171-190; create_preflight_condition_and_suite | verified |
| Create preclaim tecNO_DST before pseudo tecNO_PERMISSION before token temDISABLED (S3) | Escrow.cpp:363-396; create_preclaim_dest_pseudo_token | verified |
| Create Issue preclaim helper order (S3) | Escrow.cpp:204-280; create_preclaim_issue_helper_order | verified |
| Create MPT preclaim helper order, tecLOCKED (S3) | Escrow.cpp:282-361; create_preclaim_mpt_helper_order | verified |
| Create apply time gates fix1571, equality passes, cancel first (S4) | Escrow.cpp:451-469; create_apply_time_gates_fix1571 | verified |
| Create apply legacy time gates equality fails (S4) | Escrow.cpp:470-489; create_apply_time_gates_legacy_equality | verified |
| Reserve equality, tecINSUFFICIENT_RESERVE vs tecUNFUNDED (S4) | Escrow.cpp:496-509; create_apply_reserve_and_unfunded_equality | verified |
| Dest tag tecDST_TAG_NEEDED; DisallowXRP only DepositAuth-off (S4) | Escrow.cpp:512-526; create_apply_dest_tag_disallow | verified |
| Entry inserted before dirs; tecDIR_FULL partials (S4) | Escrow.cpp:531-590; create_apply_dir_full_partial | verified |
| Success nodes self/issuer, sfSequence/sfTransferRate gates, owner+1 (S4) | Escrow.cpp:531-552,567-590,609-612; create_apply_success_nodes_and_fields | verified |
| Lock helpers issuer==sender tecINTERNAL (S4) | Escrow.cpp:399-449; lock_helpers_issuer_is_sender | verified |
| Finish preflight condition/fulfillment pairing temMALFORMED (S5) | Escrow.cpp:649-661; finish_preflight_condition_fulfillment_pairing | verified |
| Finish fee base*(32+size/16) surcharge (S5) | Escrow.cpp:695-706; finish_fee_fulfillment_size | verified |
| Finish preclaim credentials first; token-off no existence check (S5) | Escrow.cpp:773-806; finish_preclaim_credentials_first | verified |
| Finish token helpers issuer==dest bypass, auth/freeze (S5) | Escrow.cpp:716-771; finish_preclaim_token_helpers | verified |
| Finish missing tecINTERNAL vs tecNO_TARGET by TokenEscrow (S6) | Escrow.cpp:1032-1039; finish_apply_missing_and_timing | verified |
| Finish timing strict: at FinishAfter too soon, at CancelAfter ok (S6) | Escrow.cpp:1041-1055; finish_apply_missing_and_timing | verified |
| Finish legacy inverted cancel test (S6) | Escrow.cpp:1056-1075; finish_apply_timing_legacy_inverted_cancel | verified |
| Finish condition checks after timing, tecCRYPTOCONDITION_ERROR (S6) | Escrow.cpp:1077-1114; finish_apply_condition_checks | verified |
| Finish tecNO_DST then deposit-auth finisher-as-src (S6) | Escrow.cpp:1126-1138; CredentialHelpers.cpp:360-394; finish_apply_dest_and_deposit_auth | verified |
| Finish dir-remove tefBAD_LEDGER, token-off temDISABLED partial (S6) | Escrow.cpp:1142-1211; finish_apply_dir_remove_and_token_partial | verified |
| Finish anyone releases to destination, owner-1, erase (S6) | Escrow.cpp:1030-1224; finish_apply_success_anyone_releases | verified |
| Unlock Issue helper line/reserve/limit/fee (S6) | Escrow.cpp:823-954; unlock_issue_helper | verified |
| Unlock MPT helper reserve/no-token/fixTokenEscrowV1 debit (S6) | Escrow.cpp:956-1028; unlock_mpt_helper_fix_v1 | verified |
| Cancel preflight always success; preclaim token-gated (S7) | Escrow.cpp:1235-1239,1298-1323; cancel_preflight_and_preclaim | verified |
| Cancel helpers issuer==creator tecINTERNAL, auth, no freeze (S7) | Escrow.cpp:1242-1297; cancel_preflight_and_preclaim | verified |
| Cancel timing: no CancelAfter never, equality too soon (S7) | Escrow.cpp:1340-1362; cancel_apply_timing | verified |
| Cancel anyone refunds creator only, owner-1 (S7) | Escrow.cpp:1326-1447; cancel_apply_anyone_refunds_owner | verified |
| Cancel dir/token partials (S7) | Escrow.cpp:1366-1435; cancel_apply_dir_and_token_partial | verified |
| Account-delete obligation ltESCROW tecHAS_OBLIGATIONS (S8) | DeleteAccount.cpp:197-226,351-352; account_delete_obligation | verified |
| NoZeroEscrow invariant amount bounds (S8) | InvariantCheck.cpp:359-447; invariant_no_zero_escrow | verified |
| Lifecycle create/finish, create/cancel, expired-then-cancel | Escrow.cpp:451-613,1030-1224,1326-1447; lifecycle_* cases | verified |
| Exact TER values (S8) | TER.h:87,111-114,166,244,287-363; exact_result_codes | documented-only |
| Constants digest full SHA-256 | harness/model.py; constants_canonical_sha256_full | verified |
