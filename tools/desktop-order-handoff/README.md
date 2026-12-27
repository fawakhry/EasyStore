# Desktop invoice handoff preview (offline source candidate)

Owner chose the newer Windows EasyStore, no additional spending. This candidate is a free standard-library Python validator on the preparation machine, not an EXE patch, importer, SQL client, actual TrendOS export, authorization implementation, finance writer or automatic launcher. No desktop installation, remote service, paid API or customer data is included.

## Why fail closed
Source checked in TrendOS @ 815cfdabf66f75e80fcc3f372d48761a3514ba89:
- `cloudflare-d1/src/edge-orders-service-v1.mjs` blob 3108fb8a82dcf6c7ab7bf251ae8e6576c0a73472 line 118 maps a service summary `lineId: phone`; this is NOT a stable invoice line ID and is expressly not admitted.
- `cloudflare-d1/src/employee-core-native-v1.mjs` blob 40a657ad62bd6bcb3d8f04f048479f221b2753b1 lines 80–136 exposes stable order/line identity, but associates native customer rows using phone/name join. It does not return authoritative customer_id. `externalCustomerId` is not interchangeable with internal customer master ID.
- `cloudflare-d1/src/t12-read-overlay.mjs` blob 181216bfcccf11b03a6324ff43e48400529d4be1 lines 182–204 similarly selects `external_customer_id`. The native order-to-master-customer relationship must be qualified independently before any Desktop source envelope can actually be produced.
- Existing `tools/customer-import` generates preview-first SQL, only customer contacts + dedicated identity mapping; no order import. Do not conflate it with this handoff or run production SQL.

## Preview contract
Accept only an explicitly labeled native snapshot with `orderId` text, exact authoritative `customerBinding.customerId`, independent `completeLineIds`, exact lines with department and integer quantity, snapshot/version identifiers, and positive completion/binding declarations. Reject raw service output, duplicate/foreign/missing line IDs, partial snapshots, unknown fields, weak phone/name authority, and prices/payment/tokens or other extra data. Preserve leading zero IDs and reject numeric coercions.

The validator checks structural consistency only. Declaring `bindingVerified:true` is not proof; no authentication performed, no production export exists. Stable snapshot and line inventory need future authenticated readback. Output always says `STRUCTURE_ONLY_NOT_READY_TO_POST`, `NOT_VERIFIED`, financialWrites/desktopLaunch/databaseConnection false. The deterministic SHA is a fingerprint, NOT a signature, idempotency receipt, or posting authorization.

Run only for a privately provided, separately qualified export:
```sh
python desktop_preview.py private-envelope.json private-preview.json
python -m unittest -v
```
Keep input/output private; IDs can identify customers and orders. No real customer examples should be committed. Output refuses replacing an existing file. Eight synthetic standard-library tests passed locally without creating any file or connecting to an API.

Next gates: actual authenticated native customer binding and whole-order readback including all print/laser line IDs, preserved version/evidence, Windows local recovered source/version parity (private), independent backup+restore, native invoice draft/collector role checks and isolated no-double-post tests. The original Windows book and existing customer-import files remain unchanged. No financial entries, original code, old web books or other branches modified.
