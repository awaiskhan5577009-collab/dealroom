"""Planted problems and clean controls for the document-comparison checks."""
import unittest
import compare_docs
from risks import flag, ev

SCHEDULE = ("diligence/d/documents/1.0 Transaction/acme-company-disclosure-schedules.docx",
            "Company Disclosure Schedules of Acme Holdings, Inc. to the merger with Buyer Group, Inc., dated June 1, 2024\n"
            "Schedule 3.4 Consents\nConsent is required from Listed Partner, LLC.\nSchedule 3.10 Litigation\nCase No. 2:23-cv-00111")

def contract(who):
    return (f"diligence/d/documents/5.0 Contracts/{who.split()[0].lower()}-supply-agreement.docx",
            f"Supply Agreement between Acme Holdings, Inc. and {who}, LLC dated June 1, 2024\n"
            "Acme may not undergo a change of control without the prior written consent of the other party.")

def run(*files):
    docs = [{"id": i, "path": p, "type": p.rsplit(".", 1)[1], "text": t} for i, (p, t) in enumerate((SCHEDULE, *files))]
    return sorted((l["check"], l["title"]) for l in compare_docs.check_deal("d", docs, flag, ev))

class Compare(unittest.TestCase):
    def test_clean_control(self):
        self.assertEqual(run(contract("Listed Partner"),
            ("diligence/d/documents/8.0/state-license-a.docx", "Issued June 1, 2024\nLicense No. AB-12345\nExpiration date: December 31, 2025"),
            ("diligence/d/documents/8.0/memo.docx", "Seller shall not close if any required consent has not been obtained.")), [])

    def test_consent_missing_from_schedule(self):
        self.assertEqual([c for c, _ in run(contract("Unlisted Vendor"))], ["consent"])

    def test_expired_licence_unless_renewed(self):
        old = ("diligence/d/documents/8.0/state-license-a.docx", "Issued June 1, 2024\nLicense No. AB-12345\nExpiration date: May 31, 2024")
        new = ("diligence/d/documents/8.0/state-license-b.docx", "Issued June 1, 2024\nLicense No. AB-12345\nExpiration date: May 31, 2026")
        self.assertEqual([c for c, _ in run(old)], ["expired"])
        self.assertEqual(run(old, new), [])

    def test_dispute_not_on_schedule(self):
        files = [(f"diligence/d/documents/9.0/claim-{n}.eml", "June 1, 2024\nCase No. 9:24-cv-00999") for n in (1, 2)]
        self.assertEqual([c for c, _ in run(*files)], ["omitted"])

    def test_recorded_gap(self):
        self.assertEqual([c for c, _ in run(("diligence/d/documents/2.0/note.eml", "As of June 1, 2024, the landlord consent has not been obtained for the Austin lease."))], ["gap"])

if __name__ == "__main__":
    unittest.main()
