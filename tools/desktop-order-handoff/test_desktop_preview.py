import copy
import json
import unittest
from desktop_preview import SCHEMA,SOURCE,prepare_preview,decode,ContractError

def fixture():
    return {"schema":SCHEMA,"source":SOURCE,"orderId":"0007",
      "customerBinding":{"customerId":"C-009","authority":"authoritative-customer-master","orderId":"0007"},
      "evidence":{"snapshotId":"s-1","orderVersion":"v-1","complete":True,"bindingVerified":True},
      "completeLineIds":["001","002"],"lines":[
      {"lineId":"001","orderId":"0007","department":"طباعة","quantity":2},
      {"lineId":"002","orderId":"0007","department":"ليزر","quantity":1}]}
class DesktopPreviewTests(unittest.TestCase):
    def test_preserves_identifiers_no_financial_writes_or_launch(self):
        p=prepare_preview(fixture())
        self.assertEqual(p["orderId"],"0007")
        self.assertEqual(p["customerId"],"C-009")
        self.assertEqual(p["lines"][0]["lineId"],"001")
        self.assertIs(p["financialWrites"],False)
        self.assertIs(p["desktopLaunch"],False)
        self.assertIs(p["databaseConnection"],False)
        self.assertEqual(p["evidenceAuthentication"],"NOT_VERIFIED")
        self.assertEqual(p["status"],"STRUCTURE_ONLY_NOT_READY_TO_POST")
    def test_deterministic_across_ordering(self):
        a=fixture(); b=copy.deepcopy(a); b["lines"].reverse(); b["completeLineIds"].reverse()
        self.assertEqual(prepare_preview(a),prepare_preview(b))
        b["evidence"]["orderVersion"]="v-2"
        self.assertNotEqual(prepare_preview(a)["previewFingerprint"],prepare_preview(b)["previewFingerprint"])
    def test_raw_service_projection_rejected(self):
        with self.assertRaises(ContractError):
            prepare_preview({"rows":[{"orderId":"0007","lineId":"01000000000","customerPhone":"01000000000"}]})
    def test_rejects_weak_identity_and_wrong_order(self):
        for key,val in [("authority","phone-match"),("orderId","0008"),("customerId",7)]:
            a=fixture(); a["customerBinding"][key]=val
            with self.assertRaises(ContractError):prepare_preview(a)
    def test_rejects_partial_or_duplicate_line_inventory(self):
        for field,val in [("complete",False),("bindingVerified",False)]:
            a=fixture();a["evidence"][field]=val
            with self.assertRaises(ContractError):prepare_preview(a)
        a=fixture();a["lines"].pop()
        with self.assertRaises(ContractError):prepare_preview(a)
        a=fixture();a["completeLineIds"]=["001","001"]
        with self.assertRaises(ContractError):prepare_preview(a)
        a=fixture();a["lines"][1]["lineId"]="001"
        with self.assertRaises(ContractError):prepare_preview(a)
        a=fixture();a["lines"][1]["orderId"]="other"
        with self.assertRaises(ContractError):prepare_preview(a)
    def test_extra_private_or_financial_fields_are_not_accepted(self):
        for field in ["customerPhone","amount","price","notes","token"]:
            a=fixture();a["lines"][0][field]="synthetic"
            with self.assertRaises(ContractError):prepare_preview(a)
    def test_quantity_and_department_strict(self):
        for val in [True,0,-1,1.5,"1"]:
            a=fixture();a["lines"][0]["quantity"]=val
            with self.assertRaises(ContractError):prepare_preview(a)
        a=fixture();a["lines"][0]["department"]="unknown"
        with self.assertRaises(ContractError):prepare_preview(a)
    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ContractError):decode('{"source":1,"source":2}')
        self.assertEqual(decode(json.dumps(fixture())),fixture())
if __name__=="__main__":unittest.main()
