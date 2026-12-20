"""Rules for reading one sentence about a consent. Shared by pipeline/consent_loop.py and pipeline/kg.py. Standard library only."""
import re

# ---------- reading a sentence ----------
UNREASONABLE = re.compile(r"(?i)unreasonabl[ey]\s+(?:withh\w+|delay\w*|condition\w*)(?:\s+or\s+(?:withh\w+|delay\w*|condition\w*))*")
NEG = re.compile(r"(?i)\bnot\s+(?:a\s+|an\s+|to\s+|yet\s+)?(?:consent\w*|waive\w*|approv\w+|granted)\b|\b(?:does|do|did|will)\s+not\s+consent\b|\bwithh[eo]ld[s]?\s+(?:its\s+|their\s+)?consent\b|\brefus\w+\s+(?:to\s+)?(?:give\s+|grant\s+)?(?:its\s+)?consent|\bdeclin\w+\s+(?:to\s+)?(?:give\s+|grant\s+|consent)|\bden(?:y|ies|ied)\s+(?:its\s+|their\s+)?consent|\bconsent[^.;]{0,30}\b(?:denied|withheld|refused)\b|\bnothing\b.{0,80}\bconsent|\bno\s+statement\b.{0,120}\bconsent|\bnot\s+intended\b.{0,80}\bconsent")
GRANT = [re.compile(p, re.I) for p in (
    r"\bhereby\s+(?:\w+ly\s+)*(?:consents?|waives?|approves?)\b",
    r"\b(?:consent|approval|waiver)\s+(?:is|was|has\s+been|have\s+been)\s+(?:hereby\s+)?(?:given|granted|provided|delivered)\b",
    r"\b(?:has|have)\s+(?:\w+ly\s+)?consented\b")]
CONDITIONAL = re.compile(r"(?i)\b(?:if|unless|only\s+if|provided\s+that|in\s+the\s+event|may\s+not|shall\s+not|must|until)\b")
SUBJECT = re.compile(r"(?i)assign\w*|change\s+(?:of|in)\s+control|transfer\w*|merger|transaction|acquisition|amendment|agreement|lease|licen[cs]e|contract|successor")
REQUEST = re.compile(r"(?i)\b(?:hereby\s+)?requests?\s+(?:your\s+|its\s+|the\s+)?(?:prior\s+)?(?:written\s+)?consent|\brequest(?:s|ing)?\s+(?:that\s+)?[^.;]{0,40}\bconsent\s+to\b|\bplease\s+(?:confirm|provide)[^.;]{0,40}consent|\bseek(?:s|ing)?\s+(?:your\s+|its\s+)?(?:prior\s+)?(?:written\s+)?consent|\brequests?\s+[A-Z][\w .&,]{2,50}['’]s?\s+(?:prior\s+)?(?:written\s+)?(?:\w+\s+)?(?:approval|consent)\b|\brequests?\s+that\s+[^.;]{0,60}\bprovide\s+(?:its\s+)?(?:written\s+)?consent|\brequests?\b[^;]{0,60}\b(?:response|position|confirmation)\b[^;]{0,60}\bconsent")
REMOVE = re.compile(r"(?i)\b(?:delete[sd]?|remove[sd]?|eliminate[sd]?|no\s+longer\s+(?:requires?|subject)|supersede[sd]?)\b[^.;]{0,80}\b(?:consent|change\s+of\s+control|assignment)")
CLAUSE = re.compile(r"(?i)\bprior\s+written\s+consent\b|\bwithout\s+(?:the\s+)?(?:prior\s+)?(?:written\s+)?consent\b|\bsubject\s+to\s+(?:the\s+)?(?:prior\s+)?(?:written\s+)?consent\b")
LETTER_NAME = re.compile(r"(?i)consent|waiver|estoppel|amend|notice|addendum|letter")
PLEADING = re.compile(r"(?i)\b(?:mediation|statement|answer|complaint|response|responses|rule-26|interrogator\w*|discovery|motion|brief|pleading|affirmative|subpoena|deposition|stipulat\w*|-v-)\b|-v-")
REFERENCE = re.compile(r"\b(?:Contract|Agreement|Lease|License|Licence|Case|Docket)\s+(?:No\.?|Number|#)\s*([A-Z0-9][A-Z0-9-]{3,})")

TOPIC = re.compile(r"(?i)\bconsent(?:s|ed)?\b|\bno\s+objection\b|\bestoppel\b|\b(?:waive[sd]?|waiver|approv\w+)\b[^.;]{0,120}\b(?:assign\w*|change\s+of\s+control|transfer\w*|merger|acquisition|successor)")
INTERNAL = re.compile(r"(?i)\bRESOLVED\b|\bsole\s+member\b|\bboard\s+of\s+directors\b|\bundersigned\s+directors\b|\bstockholders?\b|\bwritten\s+consent\s+of\s+the\s+(?:board|members?|stockholders?)\b")
NOT_REMOVING = re.compile(r"(?i)\b(?:nothing|not|no|neither|nor|without)\b.{0,60}\b(?:delet|remov|eliminat|supersed)")

def classify(sentence, is_letter, amends=False, subject_rx=None):
    """What one sentence does about a consent: denied, granted, waived, removed, requested, clause or None.
    A sentence must be about a consent (or a waiver of an assignment or change of control) to count. A company's own
    board or member resolutions, conditional contract wording ("if X gives consent") and consents about something other
    than an assignment, transfer or agreement (a privacy consent) are not a counterparty's consent. A clause is only
    read as deleted by an amendment or waiver."""
    s = UNREASONABLE.sub("", sentence)
    if not is_letter:
        return "clause" if CLAUSE.search(s) else None
    if not TOPIC.search(s) or INTERNAL.search(s): return None
    if re.search(r"(?i)\bconsent", s) and NEG.search(s): return "denied"
    for rx in GRANT:
        m = rx.search(s)
        if m and SUBJECT.search(s) and not CONDITIONAL.search(s): return "waived" if "waive" in m[0].lower() else "granted"
    if subject_rx and SUBJECT.search(s) and not CONDITIONAL.search(s):   # "Lakeshore consents to the transfer": the counterparty is the subject
        m = re.search("(?:" + subject_rx.pattern + r")[^.;]{0,25}?\bconsents\s+to\b", s, re.I)
        if m: return "granted"
    if amends and REMOVE.search(s) and not NOT_REMOVING.search(s): return "removed"
    if REQUEST.search(s): return "requested"
    return "clause" if CLAUSE.search(s) else None

def letterish(kind, filetype, name):
    """Documents whose sentences can grant, deny or request a consent: letters, notices and emails, not contracts,
    schedules or pleadings, and only text documents (spreadsheet rows are not sentences)."""
    return ((kind in ("consent_record", "other") or filetype == "eml" or bool(LETTER_NAME.search(name)))
            and not PLEADING.search(name) and kind != "dispute" and filetype in ("docx", "eml", "txt"))
