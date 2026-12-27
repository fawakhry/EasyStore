"""Offline TrendOS->EasyStore desktop order handoff contract, not an importer.

This is a structural check only. It does not authenticate the evidence producer,
query TrendOS, collect customer data, open an EXE, connect to SQL or post money.
Only a future qualified authorized native connector may produce an envelope.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

SCHEMA = "trendos-desktop-order-preview-v1"
SOURCE = "t12-native-order-readback"
MAX_BYTES = 1024 * 1024
TOP = {"schema", "source", "orderId", "customerBinding", "completeLineIds", "lines", "evidence"}
BINDING = {"customerId", "authority", "orderId"}
EVIDENCE = {"snapshotId", "orderVersion", "complete", "bindingVerified"}
LINE = {"lineId", "orderId", "department", "quantity"}
ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
DEPTS = {"طباعة", "ليزر"}
class ContractError(ValueError):
    pass

def exact(obj, names, label):
    if not isinstance(obj, dict) or set(obj) != names:
        raise ContractError(label + ": missing or unexpected field")
    return obj
def ident(value, label):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ContractError(label + ": stable textual identifier required")
    return value
def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ContractError("duplicate JSON key")
        obj[key] = value
    return obj

def decode(text):
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ContractError("private handoff exceeds size limit")
    try:
        return json.loads(text, object_pairs_hook=no_duplicates)
    except json.JSONDecodeError as exc:
        raise ContractError("invalid JSON") from exc

def prepare_preview(obj):
    """Return an ID-only deterministic preview; shape != evidence authenticity."""
    p = exact(obj, TOP, "envelope")
    if p["schema"] != SCHEMA or p["source"] != SOURCE:
        raise ContractError("only native-order readback contract supported")
    order = ident(p["orderId"], "orderId")
    b = exact(p["customerBinding"], BINDING, "customerBinding")
    customer = ident(b["customerId"], "customerId")
    if b["authority"] != "authoritative-customer-master" or b["orderId"] != order:
        raise ContractError("order must bind an authoritative stable customer ID")
    e = exact(p["evidence"], EVIDENCE, "evidence")
    ident(e["snapshotId"], "snapshotId")
    ident(e["orderVersion"], "orderVersion")
    if e["complete"] is not True or e["bindingVerified"] is not True:
        raise ContractError("incomplete or unresolved identity snapshot")
    declared = p["completeLineIds"]
    if not isinstance(declared, list) or not 1 <= len(declared) <= 500:
        raise ContractError("complete line inventory is required")
    expected = [ident(x, "completeLineIds member") for x in declared]
    if len(set(expected)) != len(expected):
        raise ContractError("duplicate declared line identity")
    rows = p["lines"]
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ContractError("native line inventory is not complete")
    ids, normal = set(), []
    for row in rows:
        r = exact(row, LINE, "line")
        line = ident(r["lineId"], "lineId")
        qty = r["quantity"]
        if line in ids or line not in expected or r["orderId"] != order:
            raise ContractError("duplicate, foreign or unlisted line identity")
        if not isinstance(r["department"], str) or r["department"] not in DEPTS:
            raise ContractError("unsupported department")
        if type(qty) is not int or not 1 <= qty <= 100000:
            raise ContractError("quantity must be a bounded positive integer")
        ids.add(line)
        normal.append({"lineId": line, "department": r["department"], "quantity": qty})
    normal.sort(key=lambda x: x["lineId"])
    identity = {"orderId": order, "customerId": customer, "snapshotId": e["snapshotId"],
                "orderVersion": e["orderVersion"], "lines": normal}
    payload = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {"schema": "easystore-desktop-preview-v1", "source": SOURCE, **identity,
            "previewFingerprint": hashlib.sha256(payload).hexdigest(),
            "evidenceAuthentication": "NOT_VERIFIED",
            "status": "STRUCTURE_ONLY_NOT_READY_TO_POST",
            "financialWrites": False, "desktopLaunch": False, "databaseConnection": False}
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_input", type=Path)
    parser.add_argument("private_preview", type=Path)
    args = parser.parse_args()
    if args.private_input.resolve() == args.private_preview.resolve():
        parser.error("preview must be different from input")
    try:
        with args.private_input.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ContractError("private handoff exceeds size limit")
        result = prepare_preview(decode(raw.decode("utf-8-sig")))
        with args.private_preview.open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except (ContractError, UnicodeError, OSError):
        parser.error("private handoff rejected; ensure schema and file paths are valid")
    print("Offline structure-only preview prepared. No database connection, launch or posting.")
if __name__ == "__main__":
    main()
