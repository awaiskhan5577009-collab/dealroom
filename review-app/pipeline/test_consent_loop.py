"""Tests for the consent loop. Run: python3 pipeline/test_consent_loop.py"""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consent_loop as cl

class Fake:
    """A tiny data room: id -> (file name, type, kind, text). search() needs every quoted phrase and word in the text."""
    def __init__(self, docs, kg):
        self.docs, self.kg = docs, kg
        self.meta = {i: {"name": d[0], "type": d[1], "kind": d[2]} for i, d in docs.items()}
        self.queries = []
    def search(self, q):
        self.queries.append(q)
        terms = [a or b for a, b in re.findall(r'"([^"]+)"|(\S+)', q.lower()) if (a or b) not in ("or",)]
        return [(i, 1.0) for i, d in self.docs.items() if all(t in d[3].lower() for t in terms)][:cl.HITS_PER_QUERY]
    def text(self, i): return self.docs[i][3]
    def name(self, i): return self.docs[i][0]
    def kind(self, i): return self.docs[i][2]

def kg_for(label, clause_doc, clause="Licensee shall not assign this Agreement without the prior written consent of Zephyr Optics."):
    nodes = [{"id": "Company:zephyr optics", "type": "Company", "label": label, "role": "counterparty", "documents": 2},
             {"id": "Company:acme", "type": "Company", "label": "Acme Holdings, Inc.", "role": "deal_party", "documents": 9},
             {"id": f"Document:{clause_doc}", "type": "Document", "label": "zephyr-optics-supply-agreement.docx", "kind": "contract", "doc": clause_doc}]
    edges = [{"s": f"Document:{clause_doc}", "t": "Company:zephyr optics", "rel": "NEEDS_CONSENT", "evidence": clause, "scheduled": False, "requested": False}]
    return {"nodes": nodes, "edges": edges, "by_id": {n["id"]: n for n in nodes}}

CLAUSE = "Supply Agreement between Zephyr Optics, Inc. and Acme Holdings.\nLicensee shall not assign this Agreement without the prior written consent of Zephyr Optics."

class Sentences(unittest.TestCase):
    def test_grant_and_denial(self):
        self.assertEqual(cl.classify("Zephyr Optics hereby consents to the assignment of the Agreement to Acme.", True), "granted")
        self.assertEqual(cl.classify("This letter is not a consent to any assignment of the Agreement.", True), "denied")
        self.assertEqual(cl.classify("Nothing in this Section 19.2 eliminates any consent requirement for an assignment.", True, True), "denied")
    def test_not_a_consent(self):
        self.assertIsNone(cl.classify("The sole member hereby approves the assignment of the agreement.", True))      # internal resolution
        self.assertIsNone(cl.classify("Sentinel may identify the customer only if End Customer gives written consent.", True))
        self.assertIsNone(cl.classify("Consent was obtained before the data was collected.", True))                    # not about an assignment
        self.assertEqual(cl.classify("Licensor shall not assign without the prior written consent of Zephyr.", False), "clause")
    def test_subject_must_be_the_counterparty(self):
        rx = cl.name_rx(["Zephyr Optics"])
        self.assertEqual(cl.classify("Zephyr Optics consents to the transfer of control under the Agreement.", True, False, rx), "granted")
        self.assertIsNone(cl.classify("Each Lender consents to this Amendment.", True, False, rx))
    def test_request(self):
        self.assertEqual(cl.classify("Acme requests Zephyr Optics’ prior written consent to the assignment of the Agreement.", True), "requested")
        self.assertNotEqual(cl.classify("Any notice, request, demand, consent or approval under this Agreement is effective on receipt.", True), "requested")
    def test_deletion_only_by_amendments(self):
        s = "Section 12.1 is deleted, and the consent requirement for assignment no longer applies."
        self.assertEqual(cl.classify(s, True, True), "removed")
        self.assertNotEqual(cl.classify(s, True, False), "removed")

class Names(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(cl.aliases_of("Granite Harbor Forensics LLC"), ["Granite Harbor Forensics", "Granite Harbor"])
        self.assertEqual(cl.aliases_of("Photon Grid Play, Inc."), ["Photon Grid Play", "Photon Grid"])
    def test_schedule_name_not_a_person(self):
        rx = cl.schedule_rx(cl.aliases_of("Sundaram Bell Productions, LLC"))
        self.assertIsNone(rx.search("Counsel: Priya Sundaram-Bell. Next item: Acme Co."))
        self.assertTrue(rx.search("Sundaram Bell Productions, LLC"))
        self.assertTrue(rx.search("Sundaram Bell Inc."))
    def test_defined_term_and_holder(self):
        t = cl.defined_terms('This Agreement is made with Zephyr Optics, Inc. (the “Licensor”).', ["Zephyr Optics"])
        self.assertEqual(t, {"Licensor"})
        cp, deal = cl.name_rx(["Zephyr Optics", "Licensor"]), re.compile(cl.DEAL_SIDE_WORDS + "|Acme", re.I)
        self.assertEqual(cl.holder("No assignment without the prior written consent of Licensor.", cp, deal), "counterparty")
        self.assertEqual(cl.holder("Reseller may not assign without the Company’s consent.", cp, deal), "other")
        self.assertEqual(cl.holder("No assignment is allowed.", cp, deal), "unclear")

class Verdicts(unittest.TestCase):
    def ev(self, v, aff=False): return {"verdict": v, "name": "x.docx", "affiliate": aff}
    def test_order(self):
        self.assertEqual(cl.verdict([self.ev("granted")], [])[0], "granted")
        self.assertEqual(cl.verdict([self.ev("granted"), self.ev("denied")], [])[0], "conflicting")
        self.assertEqual(cl.verdict([self.ev("denied")], [])[0], "withheld")
        self.assertEqual(cl.verdict([self.ev("requested")], [])[0], "requested")
        self.assertEqual(cl.verdict([], [{"holder": "other"}])[0], "not_required")
        self.assertEqual(cl.verdict([], [{"holder": "other"}, {"holder": "unclear"}])[0], "open")
    def test_affiliate_never_resolves(self):
        v, why = cl.verdict([self.ev("granted", True)], [])
        self.assertEqual(v, "open"); self.assertIn("affiliate", why)

class Loop(unittest.TestCase):
    def run_case(self, docs, label="Zephyr Optics, Inc."):
        docs = {1: ("zephyr-optics-supply-agreement.docx", "docx", "contract", CLAUSE), **docs}
        ctx = Fake(docs, kg_for(label, 1))
        return ctx, cl.resolve(ctx, "Company:zephyr optics", ctx.kg["edges"])
    def test_consent_found_in_first_iteration(self):
        ctx, c = self.run_case({2: ("zephyr-consent-letter.docx", "docx", "consent_record", "Zephyr Optics, Inc.\nZephyr Optics hereby consents to the assignment of the Supply Agreement to Acme Holdings in the merger.")})
        self.assertEqual((c["verdict"], c["status"], len(c["iterations"])), ("granted", "resolved", 1))
        self.assertEqual(c["evidence"][0]["doc"], 2)
    def test_unsigned_form_is_only_a_request(self):
        ctx, c = self.run_case({2: ("zephyr-consent-form.docx", "docx", "consent_record", "Proposed form for countersignature.\nZephyr Optics hereby consents to the assignment of the Supply Agreement to Acme Holdings.")})
        self.assertEqual(c["verdict"], "requested")
    def test_nothing_found_stops_when_no_new_documents(self):
        ctx, c = self.run_case({2: ("unrelated.docx", "docx", "other", "Quarterly newsletter.")})
        self.assertEqual(c["verdict"], "open")
        self.assertIn("no new documents", c["iterations"][-1].get("stop", ""))
        self.assertLessEqual(len(c["iterations"]), cl.MAX_ITER)
    def test_schedule_variant_is_resolved(self):
        ctx, c = self.run_case({3: ("agreement-and-plan-of-merger.docx", "docx", "schedule", "Schedule 4.3 Required Consents\nZephyr Optics, Inc. - supply agreement consent\nSchedule 5.1 Other")})
        self.assertEqual(c["verdict"], "scheduled")
    def test_affiliate_hit_does_not_resolve(self):
        # a different company that shares the first word; its consent letter is evidence about an affiliate only
        docs = {2: ("zephyr-labs-consent.docx", "docx", "consent_record", "Zephyr Labs LLC hereby consents to the assignment of the Services Agreement to Acme.")}
        ctx = Fake({1: ("zephyr-optics-supply-agreement.docx", "docx", "contract", CLAUSE), **docs}, kg_for("Zephyr Optics, Inc.", 1))
        ctx.kg["nodes"].append({"id": "Company:zephyr labs", "type": "Company", "label": "Zephyr Labs LLC", "role": "counterparty", "documents": 1})
        ctx.kg["by_id"] = {n["id"]: n for n in ctx.kg["nodes"]}
        c = cl.resolve(ctx, "Company:zephyr optics", ctx.kg["edges"])
        self.assertEqual(c["verdict"], "open")
    def test_graph_neighbour_found_in_iteration_three(self):
        docs = {2: ("zephyr-notice-letter.docx", "docx", "other", "Zephyr Optics hereby consents to the assignment of the Supply Agreement to Acme.")}
        docs[2] = (docs[2][0], "docx", "other", docs[2][3])
        ctx = Fake({1: ("zephyr-optics-supply-agreement.docx", "docx", "contract", CLAUSE), **docs}, kg_for("Zephyr Optics, Inc.", 1))
        ctx.search = lambda q: []        # the search finds nothing; only the graph knows the letter
        ctx.kg["nodes"].append({"id": "Document:2", "type": "Document", "label": "zephyr-notice-letter.docx", "kind": "other", "doc": 2})
        ctx.kg["edges"].append({"s": "Document:2", "t": "Company:zephyr optics", "rel": "MENTIONS", "count": 3})
        ctx.kg["by_id"] = {n["id"]: n for n in ctx.kg["nodes"]}
        c = cl.resolve(ctx, "Company:zephyr optics", [e for e in ctx.kg["edges"] if e["rel"] == "NEEDS_CONSENT"])
        self.assertEqual((c["verdict"], c["evidence"][0]["via"]), ("granted", "graph"))

class GraphView(unittest.TestCase):
    def test_case_graph(self):
        kg = kg_for("Zephyr Optics, Inc.", 1)
        g = cl.case_graph(kg, {"id": "Company:zephyr optics", "clauses": [{"doc": 1}], "evidence": [{"doc": 1, "verdict": "granted"}]})
        self.assertIn("Company:zephyr optics", {n["id"] for n in g["nodes"]})
        self.assertTrue(all(e["s"] in {n["id"] for n in g["nodes"]} and e["t"] in {n["id"] for n in g["nodes"]} for e in g["edges"]))

if __name__ == "__main__":
    unittest.main(verbosity=1)
