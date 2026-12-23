#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps below are anchors only: they do
# not verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
echo "+ git init $WORK && cd $WORK"
git init -q "$WORK" && cd "$WORK"
echo "+ git remote add origin https://github.com/postfiatorg/postfiatd.git"
git remote add origin https://github.com/postfiatorg/postfiatd.git
echo "+ git fetch --depth 1 origin $PIN"
git fetch -q --depth 1 origin "$PIN"
echo "+ git checkout FETCH_HEAD"
git checkout -q FETCH_HEAD
echo "+ git rev-parse HEAD"
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
echo "+ grep -n ttESCROW_CREATE include/xrpl/protocol/detail/transactions.macro"
grep -n "ttESCROW_CREATE" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ttESCROW_FINISH include/xrpl/protocol/detail/transactions.macro"
grep -n "ttESCROW_FINISH" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ttESCROW_CANCEL include/xrpl/protocol/detail/transactions.macro"
grep -n "ttESCROW_CANCEL" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ltESCROW include/xrpl/protocol/detail/ledger_entries.macro"
grep -n "ltESCROW" include/xrpl/protocol/detail/ledger_entries.macro
echo "+ grep -n EscrowCreate::preflight src/xrpld/app/tx/detail/Escrow.cpp"
grep -n "EscrowCreate::preflight" src/xrpld/app/tx/detail/Escrow.cpp
echo "+ grep -n EscrowFinish::doApply src/xrpld/app/tx/detail/Escrow.cpp"
grep -n "EscrowFinish::doApply" src/xrpld/app/tx/detail/Escrow.cpp
echo "+ grep -n EscrowCancel::doApply src/xrpld/app/tx/detail/Escrow.cpp"
grep -n "EscrowCancel::doApply" src/xrpld/app/tx/detail/Escrow.cpp
echo "+ grep -n featureTokenEscrow src/xrpld/app/tx/detail/Escrow.cpp"
grep -n "featureTokenEscrow" src/xrpld/app/tx/detail/Escrow.cpp
echo "+ grep -n NoZeroEscrow src/xrpld/app/tx/detail/InvariantCheck.cpp"
grep -n "NoZeroEscrow" src/xrpld/app/tx/detail/InvariantCheck.cpp
echo "+ grep -n tecCRYPTOCONDITION_ERROR include/xrpl/protocol/TER.h"
grep -n "tecCRYPTOCONDITION_ERROR" include/xrpl/protocol/TER.h
echo "UPSTREAM PIN CHECK PASS"
