#!/usr/bin/env python3
"""Government job collector.

Reads openings from SarkariResult and FreeJobAlert, and writes what each one asks for (age,
education, marks, experience, seats per category, last date) to data/govt.json:

    python3 collector/govt.py                  # writes ./data/govt.json
    python3 collector/govt.py --data data

It holds nobody's personal details. The web app compares these conditions with the person's own
details, in their browser. Pages already read are remembered in data/govt-pages.json, so each run
only opens new and changed ones. Standard library only (Python 3.9+).
"""
import argparse
import gzip
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from functools import partial

from ages import days_in, read_age
from eligibility import LANGUAGES, NUMBER, OPTIONAL, is_summary, read_experience, read_needs, subjects_in
from jobbot import USER_AGENT, load_json, log
from webpage import blocks, links, parse, short, text_of

HERE = os.path.dirname(os.path.abspath(__file__))
INDIA = timezone(timedelta(hours=5, minutes=30))
READER = 1  # raise this when the reading rules change, so remembered pages are read again
SR_INDEX = ("https://www.sarkariresult.com/wp-json/wp/v2/posts?per_page=100&page={}&orderby=modified&order=desc"
            "&_fields=id,link,title,modified")
FJA_INDEX = "https://www.freejobalert.com/latest-notifications/"

# ----------------------------------------------------------------------------- numbers

def number(text):
    """'1,254' -> 1254, '02' -> 2, 'Soon' -> None."""
    m = re.fullmatch(r"\D{0,3}(\d[\d,]*)\s*(?:posts?|\(.*\)|\*+)?\s*", (text or "").strip(), re.I)
    return int(m.group(1).replace(",", "")) if m else None


# ----------------------------------------------------------------------------- who a posting is closed to

# Groups a posting can be limited to. Short forms are matched with their case: "SC only", not "the post only".
_GROUP = r"(?:SC|ST|OBC|PwBDs?|PwDs?|PH|Divyangjan|[Dd]ivyangjan)"
CLOSED = [
    (r"(?i)\bon deputation\b|^\W*deputation\b|\bdeputation (?:basis|including|\(|/)|\(deputation|by deputation|(?:mode|method|term)[^.\n]{0,30}deputation|absorption basis|by absorption|immediate absorption|absorption through|on loan basis|foreign service terms"
     r"|completed (?:the )?probation|desire (?:a )?transfer|holding analogous|analogous posts?|\bregular service in\b|years['’]? (?:of )?regular service|officers? (?:of|under) the central(?:/state)? government", "government employees on deputation"),
    (r"\bLDCE\b|\bGDCE\b|(?i:limited departmental|general departmental|departmental (?:competitive|exam\w*|promotion)|(?:only|for) (?:departmental|serving|in-service) (?:candidates|employees|personnel|staff)|serving (?:personnel|employees) only|class[- ]?(?:iv|4|iii|3|d)\b[^.\n]{0,20}employees?|\bIR[A-Z]{2,4} officers?|officers? of indian railways|group[- ]?d employees|re-?employment basis|by promotion|inspector rpf|rpf officer)", "people already in the service"),
    (r"(?i)\b(?:open to|only|for|from|engage\w*|appoint\w* of|must have|applicants? must be|eligible) (?:the )?(?:eligible )?retired\b|\bretired (?:from|persons?|personnel|officers?|officials?|employees?|staff|government|govt|judicial|judges?|railway|bank|armed|defen[cs]e|psu|teachers?|engineers?|gazetted|senior|ds)\b|post-?retirement|superannuated|^retired\b", "retired staff"),
    (r"(?i)(?:only|exclusively) (?:for )?(?:the )?ex-?\s?service ?m[ae]n|ex-?\s?service ?m[ae]n only|ex-?agniveers? only|for ex-?\s?service ?m[ae]n\b|\bESM only\b|for armed forces personnel|only for (?:army|navy|air force)\b", "ex-servicemen"),
    (r"(?i)sports? quota|against sports|meritorious sports ?persons?|for (?:meritorious|outstanding) sports", "sports quota"),
    (r"(?i)scouts?(?: ?(?:&|and) ?guides?)? quota|cultural quota", "scouts or cultural quota"),
    (r"(?i:special (?:recruitment )?drive|backlog (?:vacanc\w+|posts?|recruitment)|(?:reserved|only|exclusively) for (?:the )?(?:scheduled (?:castes?|tribes?)|persons with|physically|differently|divyang|visually)|mahadalit|musahar)"
     rf"|\b{_GROUP}(?:\s?[/,&]\s?{_GROUP})* (?:[Cc]andidates? )?(?:only|ONLY|[Bb]acklog)\b|(?:[Rr]eserved|[Oo]nly|[Ee]xclusively) for {_GROUP}\b", "reserved categories"),
    (r"(?i)compassionate", "compassionate appointments"),
]
CLOSED = [(re.compile(p, re.M), who) for p, who in CLOSED]
# Sentences that name such a group without limiting the job to it: "Reservation for sportspersons does not apply".
NOT_LIMITING = re.compile(r"(?i)\b(?:do(?:es)? not apply|not applicable|no (?:other )?(?:age )?relax|relax\w*|reservations?|preference|prefer\w*|no right|cannot claim|no claim|will not|shall not|not be|N\.?O\.?C\b|objection certificate|proper channel|also open|or on contract|or contract|direct recruit\w*|weightage|marks|except|cannot|instructions refer)\b")


def closed_to(text):
    """The group a text limits a job to, or ''."""
    kept = "\n".join(x for x in re.split(r"(?<=[a-z0-9)])[.;]\s+|\n", text or "") if not NOT_LIMITING.search(x))
    return next((who for pattern, who in CLOSED if pattern.search(kept)), "")


NOT_A_JOB = re.compile(r"(?i)\badmissions?\b|entrance|counsel?ling|scholarship|\bresults?\b|admit card|answer key|syllabus|\bJEE|\bNEET\b|\bCUET\b|\bCLAT\b|\bAILET\b|\bGATE 20|\bCMAT\b|\bCAT 20|IIT JAM|\bC?TET\b|\bUPTET\b|\bNET\b|\bSET exam"
                       r"|\bD\.?EL\.?ED\b|\bDELED\b|\bBEd\b|B\.Ed (?:joint|entrance)|exam form|compartment|provisional|certificate|\bOTR\b|one time registration|voter|yojana|scheme|\bRTE\b|correction form|degree online form|olympiad"
                       r"|preliminary eligibility test|UPSSSC PET|\bward members?\b|dealer|licen[cs]e\b|\btenders?\b|training programme|skill development training|\bintern(?:ship)?s?\b|\bcourse\b|public distribution|\bvolunteers?\b|appraiser|expression of interest|empanel")
CONTRACT = re.compile(r"(?i)contract|temporary|\bproject\b|consultant|young professional|outsourc\w+|consolidated|tenure|walk-?in|\bJRF\b|\bSRF\b|research (?:associate|fellow|assistant)|fixed term|field (?:investigator|worker|assistant)|trainee engineer|short term|engagement|temporary basis|ad-?hoc")


# ----------------------------------------------------------------------------- places and groups

class Settings:
    def __init__(self, config):
        self.national = re.compile("|".join(f"(?:{p})" for p in config["national"]), re.I)
        self.not_government = re.compile("|".join(f"(?:{p})" for p in config["not_government"]), re.I)
        # State short forms are matched with their case ("UP" is not "up"); names ignore it.
        self.states = {s: re.compile("|".join(f"(?:{p})" for p in ps)) for s, ps in config["states"].items()}
        self.sectors = [(name, re.compile(p, re.I)) for name, p in config["sectors"]]

    def place(self, org, title, section=""):
        """'' for an all-India employer, the state's name for a state one, '?' when it is not clear."""
        named = next((s for s, p in self.states.items() if p.search(org)), "")
        state_body = re.search(r"(?i)\b(?:state|police|public service commission|subordinate|high court|district|zil[al]a?|nagar|municipal|collector\w*|vidhan|panchayat|tehsil\w*|tahsil\w*"
                               r"|legal services|staff selection (?:board|commission)|rajya|mission|secretariat|electricity|vidyut|samagra|aayog|governor)\b", org)
        if self.national.search(org) and not (named and state_body and not re.search(r"(?i)of India\b|\bnational (?:bank|institute)|central|ministry|railway", org)):
            return ""
        if named:
            return named
        titled = next((s for s, p in self.states.items() if p.search(title)), "")
        if titled:
            return titled
        if self.national.search(title):
            return ""
        return section if section in self.states else "?"

    def sector(self, org, title, place):
        found = next((name for name, p in self.sectors if p.search(f"{org} {title}")), "Other")
        return found if place in ("", "?") or found in ("Teaching", "Defence and police", "Health", "Courts") else "State government"


# ----------------------------------------------------------------------------- shared by both sites

NAME_HEAD = re.compile(r"(?i)^(?:post|posts|name|designation|discipline|stream|trade|position|branch|cadre|entry|sub-?post|category of post|role|level|seat|subject|screening discipline|engineering discipline|apprentice)\b")
EDU_HEAD = re.compile(r"(?i)qualif|eligib|educat|criteria")
EDU_NOT = re.compile(r"(?i)marks|percent|standard|desir|prefer|communit|birth|status|fee|event|physical|discipline|select")
AGE_HEAD = re.compile(r"(?i)\bage\b")
EXP_HEAD = re.compile(r"(?i)experience")
TOTAL_HEAD = re.compile(r"(?i)^(?:total|vacanc\w*|no\.? of|number of|posts?|seats?|total (?:posts?|vacanc\w*|seats?))\b")
GENERAL_HEAD = re.compile(r"(?i)^(?:ur|gen(?:eral)?|un-?reserved|open|ur ?/ ?gen\w*|gen\w* ?/ ?ur|others)(?: ?\(?(?:ur|gen)\)?)?$")
RESERVED_HEAD = re.compile(r"(?i)^(?:sc|st|obc|ews|bc|ebc|obc \(?ncl\)?|obc-ncl)$")


def key_of(name):
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def same_post(a, b):
    """How alike two spellings of a post are, 0 to 1."""
    a, b = set(key_of(a).split()), set(key_of(b).split())
    small = {"post", "posts", "the", "of", "and", "for", "in"}
    a, b = a - small, b - small
    return len(a & b) / max(len(a), len(b)) if a and b else 0


def columns(head):
    """What each column of a table holds, going by its heading."""
    roles = {}
    for i, cell in enumerate(head):
        text = cell.replace("\n", " ").strip()
        role = None
        if i and EDU_HEAD.search(text) and not EDU_NOT.search(text):
            role = "education"
        elif i and AGE_HEAD.search(text):
            role = "age"
        elif i and EXP_HEAD.search(text) and not re.search(r"(?i)desir|prefer", text):
            role = "experience"
        elif GENERAL_HEAD.match(text):
            role = "general"
        elif re.match(r"(?i)^ews$", text):
            role = "ews"
        elif RESERVED_HEAD.match(text):
            role = "reserved"
        elif i and re.search(r"(?i)height", text):
            role = "height"
        elif i and TOTAL_HEAD.match(text) and not NAME_HEAD.match(re.sub(r"(?i)^posts?$", "", text) or "x"):
            role = "total"
        if role and role not in roles:
            roles[role] = i
    return roles


def ages_in_row(head, cells):
    """["Minimum Age: 18 Years", "Maximum Age: 27 Years"] from the age columns of a row."""
    out = []
    for name, cell in zip(head[1:], cells[1:]):
        name = name.replace("\n", " ").strip()
        if AGE_HEAD.search(name) and not re.search(r"(?i)\brelax|\b(?:SC|ST|OBC|EWS|PwBD|women|female)\b(?!.*\b(?:UR|gen))", name) and re.search(r"\d|(?i:year)", cell):
            out.append(f"{name if re.search(r'(?i)min|max|upper|lower', name) or re.search(r'(?i)min|max|upper|exceed|below', cell) else 'Age'}: {cell}")
    return out


def seats_from(tables):
    """{post name: (general seats, EWS seats, all seats)} from the tables that split seats by category."""
    out = {}
    for table in tables:
        head = table[0]
        roles = columns(head)
        if "general" in roles and ("reserved" in roles or "ews" in roles):
            for row in table[1:]:
                if len(row) <= roles["general"] or re.match(r"(?i)^(?:grand )?total", row[0]):
                    continue
                general = number(row[roles["general"]])
                if general is not None:
                    ews = number(row[roles["ews"]]) if "ews" in roles and len(row) > roles["ews"] else None
                    total = number(row[-1]) if re.search(r"(?i)total", head[-1]) and len(row) == len(head) else None
                    name = row[0].replace("\n", " ")
                    out[name] = (None, None, None) if name in out else (general, ews, total)  # one name twice: not clear whose seats they are
        elif re.match(r"(?i)^category\b", head[0]) and len(head) == 2 and TOTAL_HEAD.match(head[1]):
            counts = {re.sub(r"[^a-z]", "", r[0].lower())[:7]: number(r[1]) for r in table[1:] if len(r) == 2}
            general = next((counts[k] for k in ("ur", "general", "unreser", "gen", "generalur"[:7]) if counts.get(k) is not None), None)
            if general is not None:
                out[""] = (general, counts.get("ews"), counts.get("total"))
    return out


def give_seats(posts, seats):
    """Puts the general and EWS seat counts on the posts they belong to."""
    if not seats:
        return
    if len(posts) == 1 and len(seats) == 1:
        posts[0]["general"], posts[0]["ews"] = list(seats.values())[0][:2]
        return
    rows = list(seats.items())
    in_order = len(rows) == len(posts) and all(p["total"] is None or r[1][2] is None or p["total"] == r[1][2] for p, r in zip(posts, rows))
    for i, post in enumerate(posts):
        best = max(rows, key=lambda r: same_post(r[0], post["name"]))
        holds = [r for r in rows if set(key_of(r[0]).split()) < set(key_of(post["name"]).split())]
        if same_post(best[0], post["name"]) >= 0.6:
            post["general"], post["ews"] = best[1][:2]
        elif len(holds) == 1 and sum(set(key_of(holds[0][0]).split()) < set(key_of(p["name"]).split()) for p in posts) == 1:
            post["general"], post["ews"] = holds[0][1][:2]  # "Statistics" in the seat table is "Assistant Director (Statistics)"
        elif in_order:
            post["general"], post["ews"] = rows[i][1][:2]


# "For Post Wise Eligibility Details Click Here.", said by a site about its own page.
READ_MORE = re.compile(r"(?i)[ \t&]*(?:\b(?:for )?(?:more|other|full|post[- ]?wise|trade[- ]?wise|PET)\b[^.\n]{0,40}|\b)(?:read the notification|click here)\b\.?")
FOR_WOMEN = re.compile(r"(?i)\b(?:females?|lady|ladies|matron|ayah?|dai|mahila|midwife|women)\b")
RESERVED_POST = re.compile(r"(?i)\bbacklog\b|\((?:for )?(?:SC|ST|OBC|EWS|PwBD|PwD|PH|ESM|Ex-?\s?servicem[ae]n)(?: ?[/,&] ?(?:SC|ST|OBC|EWS|PwBD))*(?: only| candidates)?\)|\b(?:SC|ST|OBC|PwBD|PwD) (?:only|candidates)\b")


def post_record(name, total=None, education="", age=None, needs=None):
    if FOR_WOMEN.search(name) and not re.search(r"(?i)\bmale\b(?! ?nurse)|\bmen\b", name):
        needs = [*(needs or []), [[{"need": "gender", "name": "female"}]]]
    if RESERVED_POST.search(name):
        needs = [*(needs or []), [[{"need": "reserved"}]]]
    for condition in (c for clause in needs or [] for way in clause for c in way):
        condition.pop("words", None)  # only for the tests
    return {"name": re.sub(r"\s+", " ", name).strip(" :–-|") or "Post", "total": total, "general": None, "ews": None,
            "age": age or {}, "needs": needs if needs is not None else [], "education": short(READ_MORE.sub("", education), 600)}


def needs_of(text, name, experience=(), fields=""):
    """Conditions from a post's eligibility text; [details] when the page does not spell them out."""
    group = closed_to("\n".join([name, text, *experience]))
    if group:
        return [[[{"need": "group", "name": group}]]]
    asked = [years for years in map(read_experience, experience) if years != -1]
    known = [y for y in asked if y is not None]
    worked = [[[{"need": "experience", "years": max(known) if known else None}]]] if asked else []
    text = "\n".join(line for line in text.split("\n") if not is_summary(line))
    if not text.strip():  # "10th, 12th, Diploma, Degree": a summary of many posts, not this one's qualification
        return [[[{"need": "details"}]]] + worked
    needs = read_needs(text, f"{name} {fields}" if fields else name)
    if worked and not (known and any(c["need"] == "experience" and c["years"] for cl in needs for alt in cl for c in alt)):
        needs += worked
    if re.search(r"(?i)\b(?:post|trade|subject|department|branch|code)s?(?: ?/ ?(?:trade|branch|post))?[- ]?wise\b[^\n]*\b(?:eligib|detail|qualif)", text):
        needs.append([[{"need": "postwise"}]])
        if re.search(r"(?i)wise[^\n]*experience", text) and not any(c["need"] == "experience" for cl in needs for alt in cl for c in alt):
            needs.append([[{"need": "experience", "years": None}]])
    if re.search(r"(?i)\bPET\b|physical (?:standard|test|efficien\w+|eligib\w+)", text) and "PET Score" not in text and not any(c["need"] == "physical" for cl in needs for alt in cl for c in alt):
        needs.append([[{"need": "physical", "text": "Physical test: see the notification"}]])
    if not any(c["need"] in ("degree", "class12", "class10", "class8", "higher", "course") for cl in needs for alt in cl for c in alt):
        needs.append([[{"need": "details"}]])
    height = male_height(text)
    if height:
        needs = [cl for cl in needs if not (cl[0][0]["need"] == "physical" and re.search(r"(?i)height", cl[0][0]["text"]))]
        needs.append([[{"need": "physical", "height": height, "text": f"Height {height} cm"}]])
    return needs


# "Candidates with one year or more of job experience are not eligible", as apprenticeships usually say.
WORKED_A_YEAR = re.compile(r"(?i)\b(?:(?:one|1)(?: \(\d+\))? year or more|more than (?:one|1) year|(?:one|1) or more years?)\b[^.;|\n]{0,45}\bexperience\b|\bexperience (?:of|for) (?:a period of )?(?:one|1) year or more|\bless than (?:one|1) year of [\w -]{0,30}experience")


def by_kind(posts, kind, page_text=""):
    """Adds what follows from the kind of job: who apprenticeships leave out, and what an age limit of 56 means."""
    fresh_only = kind == "Apprentice" and any(WORKED_A_YEAR.search(line) and not re.search(r"(?i)relax|sahayika|weightage", line) for line in page_text.split("\n"))
    for post in posts:
        if fresh_only:
            post["needs"].append([[{"need": "fresher"}]])
        if kind == "Regular" and post["age"].get("max") == [56]:  # the age limit for deputation in every central government rule
            post["needs"] = [[[{"need": "group", "name": "government employees on deputation"}]]]


UNIFORMED = re.compile(r"(?i)guard|constable|police|inspector|warder|jail|fire|watch|security|forest|driver|rifle|commandant|platoon|sepoy|soldier|chowkidar|rider|excise|escort")


def male_height(text):
    """The height asked of general male candidates, in cm."""
    for line in (text or "").split("\n"):
        if not re.search(r"(?i)height", line):
            continue
        male = re.search(r"(?i)\bmale\b[^0-9]{0,12}(1[4-9]\d(?:\.\d)?)|(1[4-9]\d(?:\.\d)?)\s*(?:cms?)?\s*(?:for|\()?\s*(?:male|men)\b", line)
        plain = re.search(r"\b(1[4-9]\d(?:\.\d)?)\b", line)
        value = (male and (male.group(1) or male.group(2))) or (plain and plain.group(1))
        if value:
            return int(float(value))
    return None


# "Only candidates from Tamil Nadu and Puducherry can attend."
_STATES = (r"(?:Tamil Nadu|Andhra Pradesh|Telangana|Karnataka|Kerala|Pu?o?n?duch?erry|Pondicherry|Goa|Maharashtra|Gujarat|Rajasthan|Punjab|Haryana|Himachal Pradesh|Uttar Pradesh|Uttarakhand|Bihar"
           r"|Jharkhand|Odisha|West Bengal|Assam|Sikkim|Manipur|Meghalaya|Mizoram|Nagaland|Tripura|Arunachal Pradesh|Delhi|Jammu|Ladakh|Chhattisgarh|Madhya Pradesh|Andaman|Lakshadweep)")
FROM_STATES = re.compile(r"[^.;\n|]*(?:(?:[Mm]ust be|[Ss]hould be|[Oo]nly(?: \w+)?) from (?:the )?(?:[Ss]tates? of )?" + _STATES + r"|^\W*(?:Candidates|Applicants) from (?:the )?(?:[Ss]tates? of )?" + _STATES + r"[^.;\n|]*\b(?:can|may) (?:apply|attend))[^.;\n|]*", re.M)


def residents_only(text):
    text = "\n".join(x for x in re.split(r"(?<=[a-z0-9)])[.;]\s+|\n", text or "") if not re.search(r"(?i)\breserv|\brelax|\bconcession|\bclaim|\bprefer|\bSC ?/ ?ST|\bOBC\b|categor|\d+ ?%", x))
    m = FROM_STATES.search(text) or re.search(r"(?i)[^.;\n|]*\b(?:\d+ years['’]? (?:of )?(?:continuous )?residen\w+|domiciled?|bona ?fide|native of|native \(|mool ?niwasi|mulniwasi|local native|permanent residents?|residents? of|residing in|local (?:residents?|candidates?|women)|schooling requirement|(?:schools?|institutions?) (?:situated|located) (?:within|in) |residents? (?:only|requirement\w*)|belong(?:ing)? to the (?:same )?(?:state|district|village|ward))\b[^.;\n|]*", text)
    return short(m.group().strip(" -:"), 160) if m and not re.search(r"(?i)certificate of domicile, if|no domicile|not required|irrespective", m.group()) else ""


def tidy_title(title):
    title = html.unescape(re.sub(r"<[^>]+>", "", title))
    title = re.split(r"\s*(?:\||–|—)\s*", title)[0]
    title = re.sub(r"(?i)\b(?:apply )?(?:online|offline) (?:application )?forms?\b|\bapply (?:online|offline)\b", " ", title)
    title = re.sub(r"(?i)\bfor (?:various )?[\d,]+ posts?\b|\brecruitment\b|\bnotification\b|\b20\d\d(?:-\d\d)?\b(?! batch)", " ", title)
    title = re.sub(r"(?i)\b(?:various|other) posts?\s*$", "Various posts", re.sub(r"\s+", " ", title).strip(" -–:"))
    return re.sub(r"(?i)\s+(?:for|in|of|and)$", "", title).strip(" -–:")


def money(text):
    """'General / OBC / EWS : 1000/-' -> 'Rs 1,000'; '0/-' -> 'Free'."""
    m = re.search(r"(?i)(?:rs\.?|₹|inr)?\s*(\d[\d,]*)(?:\.\d+)?", text or "")
    if not m:
        return ""
    value = int(m.group(1).replace(",", "") or 0)
    return "Free" if value == 0 else f"₹{value:,}"


# ----------------------------------------------------------------------------- SarkariResult

def read_sarkariresult(page, index):
    """One opening from a SarkariResult page, or None when the page is not a job."""
    title = html.unescape(index["title"]["rendered"])
    root = parse(page)
    items = blocks(root)
    start = next((i for i, b in enumerate(items) if b[0] == "h" and re.search(r"(?i)important dates?", b[2])), None)
    if start is None or NOT_A_JOB.search(title):
        return None
    heads = []
    for b in reversed(items[:start]):
        if b[0] != "h":
            break
        heads.insert(0, b[2])
    org = next((h for h in heads if not re.search(r"(?i)sarkari result|short details|advt", h)), "") or title
    stop = next((i for i, b in enumerate(items[start:], start) if b[0] == "h" and re.search(r"(?i)how to (?:fill|apply)|interested candidates|useful important links", b[2])), len(items))
    sections, current = [], None
    for b in items[start:stop]:
        if b[0] == "h":
            current = (b[2], [])
            sections.append(current)
        else:
            current[1].append(b)

    def lines(pattern):
        return [b[1] for head, body in sections if re.search(pattern, head, re.I) for b in body if b[0] in ("li", "p")]

    opens = closes = exam = ""
    for line in lines(r"important dates?"):
        days = days_in(line)
        if re.match(r"(?i).*(?:application|registration|form)s? (?:begin|start|open)|.*start date", line) and days and not opens:
            opens = days[0]
        elif re.search(r"(?i)last date|closing date", line) and not re.search(r"(?i)fee|payment|hard ?copy|complete|correction|late fee", line) and days:
            closes = min(closes, days[-1]) if closes else days[-1]
        elif re.search(r"(?i)exam date", line) and not exam:
            exam = line.split(":", 1)[-1].strip() if re.search(r"\d{4}", line) else ""
    fee_lines = lines(r"application fee")
    fee = next((money(x.split(":", 1)[1]) for x in fee_lines if ":" in x and re.match(r"(?i)\s*(?:for )?(?:gen|ur|unreserved|all)", x)), "")
    if not fee and any(re.search(r"(?i)\bno (?:application )?fee", x) for x in fee_lines):
        fee = "Free"

    age_heads = [head for head, _ in sections if re.search(r"(?i)\bage\b", head)]
    as_on = next((h for h in age_heads if days_in(h)), "")
    age_lines = lines(r"\bage\b")
    tables = [b[1] for _, body in sections for b in body if b[0] == "table"]
    height = None
    for head, body in sections:
        if re.search(r"(?i)physical", head):
            for t in (b[1] for b in body if b[0] == "table"):
                roles = columns(t[0])
                if "height" in roles:
                    row = next((r for r in t[1:] if len(r) > roles["height"] and re.search(r"(?i)\bmale\b", " ".join(r[:2])) and re.search(r"(?i)gen|ur\b|all", r[0])), None)
                    m = re.search(r"1[4-9]\d", row[roles["height"]]) if row else None
                    height = int(m.group()) if m else height

    posts = []
    for table in tables:
        roles = columns(table[0])
        if "education" not in roles or not NAME_HEAD.match(table[0][0].strip()) and not re.search(r"(?i)post|trade|discipline", table[0][0]):
            continue
        group = ""
        for row in table[1:]:
            cells = [c.strip() for c in row]
            if len(set(cells)) == 1:  # a heading across the whole table
                group = cells[0]
                continue
            if len(cells) <= roles["education"]:
                continue
            name = cells[0]
            for i in range(1, min(roles.get("total", roles["education"]), roles["education"])):
                if cells[i] != cells[0] and re.search(r"(?i)post|subject|discipline|designation|circle|department", table[0][i]) and len(cells[i]) < 60:
                    name += f" ({cells[i]})"
            education = cells[roles["education"]]
            if education and education == cells[0]:
                continue
            own_lines = [x for x in education.split("\n") if re.search(r"(?i)\bage\b", x)]
            age = (read_age(own_lines, as_on, name) if own_lines else {}) or read_age(age_lines, as_on, name)
            needs = needs_of(education, name)
            local = residents_only(f"{education}\n{group}")
            if local:
                needs.append([[{"need": "residents", "text": local}]])
            if height and not any(c["need"] == "physical" and c.get("height") for cl in needs for alt in cl for c in alt):
                needs.append([[{"need": "physical", "height": height, "text": f"Height {height} cm"}]])
            total = number(cells[roles["total"]]) if "total" in roles and len(cells) > roles["total"] else None
            posts.append(post_record(name, total, education, age, needs))
    if not posts:
        return None
    give_seats(posts, seats_from(tables))

    useful = {"apply": "", "notification": "", "website": ""}
    for label, text, url in links(root):
        if re.search(r"sarkariresult|whatsapp|t\.me|telegram|instagram|facebook|youtube|play\.google|apple\.com|twitter|//x\.com", url):
            continue
        what = f"{label} {text}"
        if re.search(r"(?i)notification|advertisement", label) and not useful["notification"]:
            useful["notification"] = url
        elif re.search(r"(?i)apply|registration|application form", label) and not useful["apply"]:
            useful["apply"] = url
        elif re.search(r"(?i)official website", what) and not useful["website"]:
            useful["website"] = url
    facts = "\n".join([title, *heads])
    kind = "Apprentice" if re.search(r"(?i)apprentic", title + " ".join(p["name"] for p in posts[:2])) else "Contract" if re.search(r"(?i)contract|outsourc", facts) else "Regular"
    by_kind(posts, kind, "\n".join(p["education"] for p in posts))
    return {"title": tidy_title(title), "org": re.sub(r"\s+", " ", org), "type": kind, "closed_to": closed_to(facts), "caution": "",
            "opens": opens, "closes": closes, "exam": short(exam, 60), "fee": fee, "salary": "", "location": "",
            "mode": "Offline" if re.search(r"(?i)offline", title + " ".join(lines(r"important dates?"))) else "Online",
            "links": useful, "posts": posts}


# ----------------------------------------------------------------------------- FreeJobAlert

FJA_END = re.compile(r"(?i)^(?:more government jobs|official source|about the author|other posts you might|important links|disclaimer|frequently asked|.* important links\b|.*\bfaqs?\b)")
KEY_VALUE_HEAD = re.compile(r"(?i)^(?:particulars?|organi[sz]ation|organization name|organisation name|company name|establishment|detail|details|recruiting|recruitment name|name of|field|item|description|post name|office|department|employer|authority|institute)\b")
# The second heading of a table with one row per post: "Post Name | Essential Qualification and Experience", "Post Name | Total Posts".
COLUMN_HEAD = re.compile(r"(?i)(?:\W|\b(?:total|number|no|of|the|and|or|with|as|on|minimum|maximum|upper|lower|required?|essential|prescribed|educational?|academic|eligibility|criteria|qualifications?|experience|posts?|vacanc(?:y|ies)|seats?|age|limit|summary|details)\b)+")
# What the lines under a heading are about. The heading nearest to a line decides; the first match in this list wins.
HEAD_KINDS = [
    ("experience", re.compile(r"(?i)experience(?!.*(?:qualif|educat))(?<!qualification and experience)(?<!qualifications and experience)")),
    ("age", re.compile(r"(?i)\bage\b(?!.*(?:qualif|educat))")),
    ("other", re.compile(r"(?i)\bother\b|additional|general (?:conditions|eligib)|conditions|nationality|domicile|residen|language|character|marital")),
    ("education", re.compile(r"(?i)qualif|educat|who can (?:apply|attend)|who may|you may be eligible|eligib|criteria")),
]
SKIP_HEAD = re.compile(r"(?i)desir(?:ab|ed)|prefer|advantage|how to|select|exam|syllab|document|enclos|\bfee\b|salary(?!.*eligib)|pay scale|pay and|stipend|\bdates?\b|relax|cut-?off|equivalen|recogni|about\b|important|cannot|not eligible|should not"
                       r"|medical|glance|overview|summary|cent(?:re|er)s?\b|reservation|rules for|verification|disqualif|instructions|terms|job description|duties|responsib|skills|\bbond\b|latest update|nature of work|what the")
QUALIFICATION_WORD = re.compile(r"(?i)degree|graduat|diploma|\bpass(?:ed)?\b|\b(?:10|12)(?:th)?\b|matric|intermediate|b\.? ?tech|\bb\.? ?e\b|\bb\.? ?sc\b|\bbca\b|\bmca\b|master|ph\.? ?d|\biti\b|class|s\.?s\.?l\.?c|puc\b|literate|standard|bachelor|post ?graduat|certificate|ll\.? ?b|mbbs|chartered"
                                r"|\bm\.? ?(?:sc|tech|com|phil|lib|ed|pharm\w*)\b|\bm\. ?[ae]\b|\bm\.?e\.? ?/ ?m\.? ?tech|\bmba\b|\bpgdm?\b|\bmsw\b|\bll\. ?m\b|\bp\.? ?g\b\.? (?:in|degree|qualif\w+)|\b[gad]nm\b|\bd\.? ?mlt\b"
                                r"|high ?school|secondary|\bntc\b|\bcopa\b|\bamie\b|post-? ?doctor|company secretar(?:y|ies)|cost accountant|auxiliary nurse")
LABEL = re.compile(r"(?i)\s*((?:minimum |essential |educational |required |upper |maximum |prescribed |academic |and |& |/ ?)*(?:qualifications?(?: and experience)?|education|eligibility(?: criteria)?|experience|age(?: limit)?|essential))\s*(?:\([^)]*\))?\s*[:–-]\s*(.+)", re.S)
ONE_OF = re.compile(r"(?i)\b(?:any ?one|either|one) of\b|any of the following|either option|(?:two|three|four|five|2|3|4|5) alternative|alternatives?\b|\bany one\b|following options")
LISTED = re.compile(r"(?i)\b(?:in |from |of )?(?:any (?:one )?of )?(?:the |a |an )?(?:following|listed|above|prescribed|specified|notified)(?: (?:engineering|relevant|accepted))? (?:disciplines?|branch(?:es)?|subjects?|streams?|fields?|trades?|speciali[sz]ations?)(?: listed)?(?: below| above| in the (?:notice|notification|advertisement))?"
                    r"|\b(?:in )?(?:the )?(?:disciplines?|branch(?:es)?|subjects?|streams?|fields?)(?: as)? (?:listed|given|mentioned|specified|shown)(?: below| above| in the (?:notice|notification|advertisement))?|\bin (?:one of )?(?:those|these) disciplines")


# Experience and marks that a page may state away from the post they are for.
YEARS_ASKED = re.compile(r"(?i)\b(?:" + NUMBER + r")\s*(?:\([\w+ ]{1,12}\)\s*)?\+?\s*(?:(?:-|–|to)\s*\d+\s*)?(?:years?|yrs?|months?)['’]?(?: or more)?[^.;\n|]{0,90}experience|\bexperience[^.;\n|]{0,70}\b\d+\s*\+?\s*(?:years?|yrs?)")
MARKS_ASKED = re.compile(r"(?i)\b[4-9]\d(?:\.\d+)?\s?(?:%|per ?cent)|\bcgpa\b[^.;\n|]{0,20}\d")
NOT_ASKING = re.compile(r"(?i)\b(?:relax\w*|concession|weightage|exam\w*|test|interview|merit|shortlist\w*|qualifying marks|disabilit\w+|vision|salary|pay|hra|da|increment|fee|gst|contribution|reservation|(?:not|nil|no) (?:\w+ ){0,3}experience|experience (?:is )?not|fellowship|jrf\b.*srf)\b")


def asked_elsewhere(placed, posts, owners_of):
    """[(the posts it is under, sentence)] for every sentence that asks for years of experience or marks."""
    out = []
    for path, b in placed:
        if any(SKIP_HEAD.search(h) and not re.search(r"(?i)glance|overview|summary|essential", h) for h in path):
            continue
        owners = owners_of(path)
        lines = [b[1]] if b[0] in ("p", "li") else []
        if b[0] == "table" and b[1] and b[1][0] and (name_column(b[1]) is None or len(posts.all) == 1):  # tables by post have been read already
            unwanted = {i for i, cell in enumerate(b[1][0]) if re.search(r"(?i)desir|prefer|salary|pay|remuneration|relax", cell)}
            lines = [" | ".join(c for i, c in enumerate(r) if i not in unwanted) for r in b[1]]
        for line in lines:
            for sentence in re.split(r"(?<=[a-z0-9)])[.;]\s+|\n", line):
                if (YEARS_ASKED.search(sentence) or MARKS_ASKED.search(sentence)) and not OPTIONAL.search(sentence) and not NOT_ASKING.search(sentence):
                    out.append((owners, re.sub(r"\s+", " ", sentence).strip(" .")))
    return out


def conditions_in(needs, *kinds):
    return [c for clause in needs for way in clause for c in way if c["need"] in kinds]


def add_missed(records, sources, asked):
    """Puts on each post what the page asks for elsewhere and its own text does not mention."""
    detailed = {"experience": any(conditions_in(r["needs"], "experience") for r in records), "marks": any(c.get("percent") or c.get("cgpa") for r in records for c in conditions_in(r["needs"], "degree"))}
    names = [(r, f" {Posts.plain(r['name'])} ") for r in records]
    for owners, sentence in asked:
        about = "experience" if YEARS_ASKED.search(sentence) else "marks"
        words = f" {key_of(sentence)} "
        named = [r for r, name in names if name.strip() and name in words]
        for record, source in zip(records, sources):
            theirs = any(o is source for o in owners) or any(r is record for r in named) or len(records) == 1
            if not theirs and (owners or named or detailed[about]):
                continue  # it is about another post, or the page says it post by post
            if about == "experience" and not any(c["need"] == "group" or c["years"] is not None for c in conditions_in(record["needs"], "experience", "group")):
                years = read_experience(sentence)
                if years != -1 and (years or not conditions_in(record["needs"], "experience")):
                    record["needs"].append([[{"need": "experience", "years": years}]] if theirs else [[{"need": "unclear", "text": short(sentence, 200)}]])
            elif about == "marks" and not any(c.get("percent") or c.get("cgpa") for c in conditions_in(record["needs"], "degree", "class12", "class10")) and not any(c.get("text") == short(sentence, 200) for c in conditions_in(record["needs"], "unclear")):
                record["needs"].append([[{"need": "unclear", "text": short(sentence, 200)}]])


NOT_SHOWN = re.compile(r"(?i)\W*(?:age relaxation|pay|salary|vacanc\w+|reservation|nature of (?:the )?(?:appointment|post|job)|tenure|stipend|selection)\b[^:]{0,30}:")


def without_summary(education):
    """A post's qualification lines without the table's short "Degree in the listed streams" when the full text is there too."""
    brief = [x for x in education if LISTED.search(x) and len(x) < 160 and not re.search(r"(?i)\bgate\b|\bnet\b|experience|licen|certificate|typing|cgpa|knowledge|first (?:class|division)", x)]
    full = [x for x in education if not LISTED.search(x) and re.search(r"(?i)(?:degree|diploma|graduat\w+|bachelor\S*|master\S*|b\.? ?sc\.?|m\.? ?sc\.?)\s(?:\S+\s){0,4}?(?:in|of)\b|b\.? ?tech|\bb\.? ?e\b", x) and subjects_in(x)]
    if not brief or not full:
        return education
    marks = [m.group(1) for x in brief for m in [re.search(r"\b([4-9]\d(?:\.\d+)?)\s?%", x)] if m]
    kept = [x for x in education if x not in brief]
    return kept + [f"Minimum {marks[0]}% marks"] if marks and not re.search(r"\d\s?%", " ".join(full)) else kept


def article_of(items):
    start = next((i for i, b in enumerate(items) if b[0] == "h" and b[1] == 1), 0)
    stop = next((i for i, b in enumerate(items[start + 1:], start + 1)
                 if (b[0] == "h" and FJA_END.search(b[2])) or (b[0] == "p" and re.match(r"(?i)know someone who can apply|more government jobs", b[1]))), len(items))
    return items[start:stop]


def under_headings(items):
    """(headings above it, block) for every block of an article, leaving out the article's own title."""
    path = []
    for b in items:
        if b[0] == "h":
            path = [h for h in path if h[0] < b[1]] + [(b[1], b[2])]
        else:
            yield [text for level, text in path if level > 1], b


def has_names(table, i):
    """True when most cells of a column are words, not counts or codes."""
    cells = [row[i] for row in table[1:] if len(row) > i and row[i].strip()]
    return sum(bool(re.search(r"[A-Za-z]{4}", c)) for c in cells) > len(cells) / 2


def name_column(table):
    """The column of a table that holds the post names, or None."""
    for i, cell in enumerate(table[0][:3]):
        text = cell.replace("\n", " ").strip()
        if re.match(r"(?i)^(?:post|category|trade|discipline|job) ?(?:codes?|no|id|number)\b|^codes?\b|^posts$" if i else r"(?i)^(?:post|category|trade|job) ?(?:codes?|no|id|number)\b|^codes?\b", text):
            if has_names(table, i) and not any(NAME_HEAD.match(c.strip()) for c in table[0][i + 1:3]):  # "Post Code / Post": "02 - Project Associate-I"
                return i
            continue
        if NAME_HEAD.match(text):
            return i
    return None


GROUP_HEAD = re.compile(r"(?i)^(?:row|area|section|department|unit|functional group|group|project|centre|center|lab(?:oratory)?|wing|designated)\b")
PLAIN_HEAD = re.compile(r"(?i)qualif|eligib|who can|criteria|posts? and|vacanc|overview|glance|details|educat|important|recruitment")


def disciplines_in(items):
    """The subjects of a "the accepted disciplines are:" list, as one text; '' when there is none."""
    found, listing = [], False
    for b in items:
        if b[0] == "p":
            m = re.search(r"(?i)\b(?:disciplines?|branches|streams)\b[^.:]{0,60}(?:\bare\b|\binclude\b|:)\s*(.*)", b[1], re.S)
            listing = bool(m) and len(m.group(1)) < 12
            if m and not listing and len(subjects_in(m.group(1))) > 1:
                found.append(m.group(1))
        elif b[0] == "li" and listing and len(b[1]) < 90 and subjects_in(b[1]):
            found.append(b[1])
        elif b[0] != "li":
            listing = False
    return ", ".join(found)[:1500]


def fields_by_heading(placed, owners_of):
    """[(post, its subjects as text)] from lists under a heading such as "Technical Assistant: Eligible Disciplines"."""
    found = {}
    for path, b in placed:
        if path and b[0] == "li" and len(b[1]) < 90 and re.search(r"(?i)\b(?:eligible|accepted|prescribed|relevant|specified|allied)\s+(?:disciplines?|branch(?:es)?|streams?|fields?)\b", path[-1]) and subjects_in(b[1]):
            found.setdefault(tuple(path), []).append(b[1])
    return [(owner, ", ".join(names)) for path, names in found.items() for owner in owners_of(list(path))]


RANK = re.compile(r"\b(?:i{1,3}|iv|v|vi|\d{1,2}|a|b|c)\b")
TWIN = "\x03"  # marks the second and later posts of the same name
SERIAL = re.compile(r"(?i)^\s*(?:sl|sr|s)\.? ?no\.? ?(\d+)")
# A table cell that only points somewhere else: "Any one of the three pathways listed below".
POINTER = re.compile(r"(?i)\W*(?:see|refer(?: to)?|as (?:listed|given|shown)|any ?one of|one of|either of)\b[^.;\n]{0,60}\b(?:below|above|table|list)\b[^.;\n]{0,20}")


class Posts:
    """The posts of one article, gathered from its tables, headings and lists under slightly different names."""

    def __init__(self):
        self.all = {}

    @staticmethod
    def plain(name):
        name = re.sub(r"(?i)^\s*(?:(?:sl|sr|s)\.? ?no\.? ?|(?:post|advt) ?(?:code|no)\.? ?)\d+[a-z]?\s*[-–:.)]+\s*", "", name.split(TWIN)[0])
        name = re.sub(r"(?i)\((?:[^()]*\b\d+ (?:posts?|vacanc\w+|seats?)|[^()]*\bmaximum \d+ years)\b[^()]*\)", " ", name)
        name = re.sub(r"\((?:[A-Z&/.-]{2,8}|(?:Recruitment|Post|Advt|Code|Ref)[^)]*)\)", " ", name)
        return key_of(re.sub(r"(?i)^\d+[.)]\s*|\b(?:eligibility|qualifications?|criteria)\b(?: (?:for|of))?(?: the)?|\bposts?\b", " ", name))

    def find(self, name, loose=False):
        """The post a name refers to. loose: also when a heading only contains the post's name."""
        want = self.plain(name)
        if not want or not self.all:
            return None
        scored = []
        for known, record in self.all.items():
            have = self.plain(known)
            score = 1.0 if have == want else same_post(have, want)
            if RANK.findall(have) != RANK.findall(want) and score < 1:
                if RANK.search(have) and RANK.search(want):
                    score = 0  # "Assistant Grade II" is not "Assistant Grade III"
                else:  # "Trainee Engineer" for "Trainee Engineer-I", when there is no II
                    bare = lambda text: RANK.sub("", text).split()
                    twins = [k for k in self.all if bare(self.plain(k)) == bare(have)]
                    score = 0.9 if len(twins) == 1 and bare(have) == bare(want) else 0
            elif loose and score < 0.75 and len(have) > 5 and set(have.split()) <= set(want.split()):
                score = 0.75 + score / 10
            scored.append((score, known, record))
        score, _, record = max(scored, key=lambda x: x[0])
        return record if score >= 0.75 else None

    def named_in(self, text, loose=True):
        """The posts a heading or a combined row names: "PC-1 Research Associate (MoES)", "JRF / Project Associate-I"."""
        rows = [r for r in self.all.values() if r.get("of") and r["of"] == self.plain(text)]
        if rows:
            return rows
        whole = self.find(text)
        if whole is not None:
            return [whole]
        left, out = f" {self.plain(text)} ", []
        about = re.search(r"(?i)qualif|eligib|age limit", text)
        for have, record in sorted(((self.plain(k), r) for k, r in self.all.items() if TWIN not in k), key=lambda x: -len(x[0])):
            if (len(have) > 5 or about and len(have) > 2) and f" {have} " in left:
                out.append(record)
                left = left.replace(f" {have} ", " | ")
        if out or not loose:
            return out
        near = self.find(text, loose=True)
        return [] if near is None else [near]

    def holding(self, name):
        """The one post whose longer name holds this one: "Statistics" for "Assistant Director (Statistics)"."""
        words = set(self.plain(name).split())
        held = [record for known, record in self.all.items() if words < set(key_of(known).split())]
        return held[0] if len(held) == 1 and any(len(w) > 4 for w in words) else None

    @staticmethod
    def tidy(name):
        """'2. Project Associate-I' and '02 - Project Associate-I' without their number."""
        return re.sub(r"\s+", " ", re.sub(r"^\s*(?:\d+[.)]\s*|(?:[A-Z]{1,4}[ -]?)?\d{1,3}\s+[-–:]\s+|\d{3}\s+(?=[A-Z]))", "", name)).strip(" :–-")

    def blank(self, name, like=None):
        """A new post. like: the post of the same name it stands next to."""
        twins = sum(self.plain(k) == self.plain(name) for k in self.all) if like is not None else 0
        record = self.all[name + (f"{TWIN}{twins + 1}" if like is not None else "")] = {"education": [], "experience": [], "age": [], "total": None, "like": like}
        return record

    def add(self, name, known_first=False, apart=()):
        """The posts a table row is about, usually one. apart: posts from other rows of the same table, never the same one."""
        coded, name = self.find(name), self.tidy(name)
        if not name or re.match(r"(?i)^(?:grand |sub ?-?)?total\b|^\d+$|^all (?:the )?posts|^note\b|^[-–]+$|^(?:sc|st|obc|ur|ews|pwbd)$", name):
            return []
        found = coded or self.find(name)
        if found is None and known_first:
            found = self.holding(name)
            rows = [r for r in self.all.values() if r.get("of") and r["of"] == self.plain(name)]
            if rows:
                return rows
            if found is None and any(p["education"] for p in self.all.values()):
                several = self.named_in(name, loose=False)
                if several:
                    return several
        if any(found is record and self.plain(other) != self.plain(name) for other, record in apart):
            found = None
        return [self.blank(name) if found is None else found]


def read_freejobalert(page, row):
    """One opening from a FreeJobAlert article, or None when it is not a job."""
    listing = {}
    for block in re.findall(r'(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else data.get("@graph", [data]):
            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                listing = item
    root = parse(page)
    items = article_of(blocks(root))
    if not items:
        return None
    title = items[0][2] if items[0][0] == "h" else row["post"]
    if NOT_A_JOB.search(f"{title} {row['post']}"):
        return None
    org = ((listing.get("hiringOrganization") or {}).get("name") or row["board"]).strip()
    placed = list(under_headings(items[1:]))
    listed_disciplines = disciplines_in(items)

    overview, tables, intro, conditions = {}, [], [], []
    for path, b in placed:
        head = path[-1] if path else ""
        if b[0] == "table":
            table = [r for r in b[1] if r]
            if not table:
                continue
            by_post = len(table) > 1 and len(table[0]) == 2 and name_column(table) == 0 and bool(set(columns(table[0])) & {"education", "experience", "age", "total"}) and COLUMN_HEAD.fullmatch(table[0][1].strip())
            if not by_post and all(len(r) == 2 for r in table) and (KEY_VALUE_HEAD.match(table[0][0]) or re.search(r"(?i)overview|glance|quick facts|highlights|summary", head)):
                for k, v in table:
                    overview.setdefault(key_of(k), v)
            else:
                tables.append((path, table))
        elif not path and b[0] == "p" and len(b[1]) > 90:
            intro.append(b[1])
        if any(re.search(r"(?i)eligib|qualif|who (?:can|cannot|may|should)|\bage\b|conditions|experience|domicile|residen|nationality|language", h) for h in path) and not any(re.search(r"(?i)relax|desirab|prefer", h) and "essential" not in h.lower() for h in path):
            conditions += [b[1]] if b[0] in ("li", "p") else [" | ".join(r) for r in b[1]]

    def known(*names):
        return next((overview[k] for n in names for k in overview if k == n or k.startswith(n)), "")

    # 1. Posts and their conditions from tables with one row per post.
    posts = Posts()
    for with_education in (True, False):  # tables with the qualification name the posts best
        for path, table in tables:
            roles, at, family = columns(table[0]), name_column(table), ""
            if at is None and with_education and "education" in roles and len(table) > 2 and GROUP_HEAD.match(table[0][0].strip()) and has_names(table, 0) \
                    and any(re.search(r"(?i)qualif|eligib|who can|posts?\b", h) for h in path) and not any(re.search(r"(?i)exam|selection|syllabus|physical|\bfee\b", h) for h in path):
                at = 0  # one row per section or project; under a heading that names a post, each row is that post
                family = "" if not path or PLAIN_HEAD.search(path[-1]) else posts.tidy(re.sub(r"\([^()]*\d+ posts?\)", " ", path[-1]))
            if at is None or not set(roles) & {"education", "experience", "age", "total"} or ("education" in roles) != with_education:
                continue
            if any(re.search(r"(?i)exam|selection|syllabus|relax|physical|\bfee\b|salary|stipend|\bpay\b|centre", h) for h in path) and not with_education:
                continue
            labels = {(re.match(r"([^:]{4,40}):\s+\S", r[at].strip()) or [""])[0] and r[at].split(":")[0] for r in table[1:] if len(r) > at and not re.match(r"(?i)^(?:grand )?total", r[0])}
            label = labels.pop() + ":" if len(labels) == 1 and len(table) > 2 and "" not in labels else ""  # "Individual Consultant: BIM Manager"
            here = []
            by_category = sum(bool(re.match(r"(?i)^(?:ur|gen(?:eral)?|un-?reserved|sc|st|obc|ews|pwbd)\b", r[at].strip())) for r in table[1:] if len(r) > at) > 1
            for cells in table[1:]:
                if len(cells) <= at or (len(set(cells)) == 1 and len(cells) > 1) or by_category:
                    continue
                name = f"{family} ({cells[at].strip()})" if family else cells[at].strip().removeprefix(label)
                several = [n for n in re.split(r"\s*;\s*", name) if len(n) > 3] if with_education and "(" not in name else [name]
                listed = [n for n in re.split(r",\s*|\s+and\s+", name) if posts.find(n)] if not with_education else []
                several = listed if len(listed) > 1 else several  # "Fire Officer, Technical Officer and Junior Engineer | 35 Years"
                asked = cells[roles["education"]].strip() if with_education and len(cells) > roles["education"] else ""
                for one in several:  # "Site Engineer; BIM Manager" is two posts
                    about = posts.add(one, known_first=not with_education, apart=here if with_education else ())
                    above = next((r for other, r in here if posts.plain(other) == posts.plain(one)), None) if about and with_education else None
                    if above is not None and asked and above["education"] and asked not in above["education"]:
                        if re.match(r"(?i)\W*(?:or\b|option|alternative)", asked):  # one post, another way in
                            above["education"][-1] += "\nOR " + re.sub(r"(?i)^\W*or\b\s*", "", asked)
                            continue
                        about = [posts.blank(posts.tidy(one), like=above)]  # the same name for another subject
                    for record in about:
                        if family:
                            record["of"] = posts.plain(family)
                        here.append((one, record))
                        record["age"] += [x for x in (ages_in_row(table[0], cells) if "age" in roles else []) if x not in record["age"]]
                        for role in ("education", "experience"):
                            if role in roles and len(cells) > roles[role] and cells[roles[role]].strip(" -–") not in ("", "NA") and cells[roles[role]] not in record[role] and not POINTER.fullmatch(cells[roles[role]].strip()):
                                record[role].append(cells[roles[role]])
                        if "total" in roles and len(cells) > roles["total"] and record["total"] is None and len(several) == len(about) == 1:
                            record["total"] = number(cells[roles["total"]])

    owners = {}

    def owners_of(path):
        """The posts the nearest heading names, if any."""
        key = tuple(path)
        if key not in owners:
            head, owners[key] = next(((h, r) for h, r in ((h, posts.named_in(h)) for h in reversed(path)) if r), ("", []))
            serial = SERIAL.match(head)
            if serial and len(owners[key]) == 1:  # "Sl. No. 07 - Officer (C)" and "Sl. No. 08 - Officer (C)" are two posts
                first = owners[key][0]
                if first.setdefault("serial", serial.group(1)) != serial.group(1):
                    twin = next((r for r in posts.all.values() if r.get("like") is first and r.get("serial") == serial.group(1)), None)
                    if twin is None:
                        twin = posts.blank(next(k for k, r in posts.all.items() if r is first), like=first)
                        twin["serial"] = serial.group(1)
                    owners[key] = [twin]
        return owners[key]

    # 2. Conditions written as lists and sentences under "Who Can Apply" and similar headings.
    general = {"education": [], "experience": [], "age": []}
    prose = {"education": [], "experience": [], "age": []}
    lead, off, last_path = "", False, None
    for path, b in placed:
        if path != last_path:
            lead, off, last_path = "", False, path
        if any(SKIP_HEAD.search(h) for h in path):
            continue
        kind = next((k for h in reversed(path) for k, pattern in HEAD_KINDS if pattern.search(h)), None)
        named = owners_of(path) if len(posts.all) > 1 else []
        bags = named or [general]
        if b[0] == "table":
            roles = columns(b[1][0]) if b[1] and b[1][0] else {}
            if "education" in roles and name_column(b[1]) is None and kind == "education" and re.match(r"(?i)^(?:option|alternative|s\.? ?(?:l|r|no)|#|no)", b[1][0][0]):
                ways = [r[roles["education"]] for r in b[1][1:] if len(r) > roles["education"]]
                joined = "\nOR ".join(ways) if re.match(r"(?i)option|alternative", b[1][0][0]) or ONE_OF.search(lead) else "\n".join(ways)
                for bag in bags:
                    bag["education"].append(joined)
            continue
        text = b[1].strip()
        if b[0] == "p":
            lead = text
            if re.match(r"(?i)(?:the )?(?:desirable|preferred|preference|desired|skills?|key skills|added advantage|job profile|duties|responsibilit)", text):
                off = True
                continue
            if re.match(r"(?i)(?:the )?(?:essential|other conditions|qualification|eligibility|educational|age|minimum)\b", text):
                off = False
        if off:
            continue
        labelled = LABEL.match(text)
        if labelled:
            word = labelled.group(1).lower()
            role = "experience" if "experience" in word and "qualif" not in word else "age" if re.search(r"\bage\b", word) else "education"
            for bag in bags:
                bag[role].append(text if role == "age" else labelled.group(2))
        elif b[0] == "li" and kind in general:
            opening = re.match(r"([^:]{4,90}):\s+(.{8,})", text, re.S)
            own = posts.find(opening.group(1)) if opening and QUALIFICATION_WORD.search(opening.group(2)) else None
            if own is not None:
                own[kind].append(opening.group(2))
            elif kind != "education" or QUALIFICATION_WORD.search(text) or re.search(r"(?i)experience|knowledge|typing|speed|licen[cs]e|marks|gate\b|^or\b|\bor$", text):
                for target in (bag[kind] for bag in bags):
                    another = target and target[-1].endswith("\x01")
                    if another:
                        target[-1] = target[-1][:-1]
                    target.append(("OR " if another and ONE_OF.search(lead) else "") + text + ("\x01" if ONE_OF.search(lead) else ""))
        elif b[0] == "p" and kind in prose:
            for sentence in re.split(r"(?<=[a-z0-9)])\.\s+(?=[A-Z])", text):
                if re.search(r"(?i)does not (?:specify|mention|state|print|give)|refer to|(?:should|can|must) check|official notification|the notice (?:gives|prints|lists)|\brelax", sentence) or (kind == "education" and not QUALIFICATION_WORD.search(sentence)):
                    continue
                if named:
                    for bag in named:
                        bag.setdefault("prose_" + kind, []).append(sentence)
                else:
                    prose[kind].append(sentence)
    for bag in [general, *posts.all.values()]:
        for role in ("education", "experience", "age"):
            bag[role] = [x.rstrip("\x01") for x in bag[role]]
    for record in posts.all.values():
        for role in ("education", "experience", "age"):
            record[role] = record[role] or record.get("prose_" + role, [])
    for record in posts.all.values():  # an age table names a post once, for all of the same name
        if record.get("like"):
            for role in ("experience", "age"):
                record[role] = record[role] or record["like"][role]

    # 3. What holds for the whole page.
    page_education = general["education"] or [x for x in (known("qualification", "educational qualification", "essential qualification", "minimum qualification", "eligibility", "who can apply", "who can attend"),) if QUALIFICATION_WORD.search(x)] or prose["education"]
    if not page_education:
        page_education = [s for line in intro for s in re.split(r"(?<=[a-z0-9)])\.\s+(?=[A-Z])", line) if QUALIFICATION_WORD.search(s) and re.search(r"(?i)can apply|requires?|needs?|must have|qualification (?:is|for)|eligible", s) and not re.search(r"(?i)quick answer|official notification", s)][:2]
    page_experience = general["experience"] or [x for x in (known("experience"),) if x] or prose["experience"]
    page_age = general["age"] + [f"{k}: {v}" for k, v in overview.items() if re.search(r"\bage\b|\bborn\b|birth", k) and not re.search(r"relax", k)] or prose["age"]
    if not page_age:
        page_age = [s for line in conditions + intro for s in re.split(r"(?<=[a-z])\.\s", line) if re.search(r"(?i)\bage\b", s) and re.search(r"\d{2}", s)][:4]
    as_on = next((s for s in [known("age calculation date", "age counted", "age reckoned", "age limit cut", "age as on"), *page_age, *conditions, *(" ".join(t[0]) for _, t in tables if "age" in columns(t[0]))]
                  if s and days_in(s) and re.search(r"(?i)\bage\b|as on|as of|reckon|^\W*\d", s) and not re.search(r"(?i)born|last date to apply", s)), "")
    no_age_limit = any(re.search(r"(?i)(?:does not|not) (?:specify|mention|state|print|give|prescribe)[^.]*\bage(?: limit)?\b(?! relax)(?! calc)", x) and not re.search(r"(?i)relaxation in|\bage relaxation\b", x) for _, b in placed if b[0] in ("p", "li") for x in re.split(r"\.\s", b[1]))

    total = number(re.sub(r"\(.*", "", known("total vacancies", "vacancies", "no of posts", "number of posts", "posts", "seats"))) or number((re.search(r"([\d,]+) Posts?", row["post"]) or [None, ""])[1])
    if not posts.all:
        name = re.sub(r"\s*[–-]\s*[\d,]+ Posts?$", "", row["post"]) or known("post name", "post")
        posts.all[name] = {"education": page_education, "experience": page_experience, "age": [], "total": total}
    fields = fields_by_heading(placed, owners_of)
    single = len(posts.all) == 1
    nobody_has_own = not any(p["education"] for p in posts.all.values())
    records = []
    for name, p in posts.all.items():
        education = without_summary(p["education"]) or (page_education if single or nobody_has_own else [])
        experience = p["experience"] or (page_experience if single or nobody_has_own else [])
        lines = "\n".join(education)
        if listed_disciplines and LISTED.search(lines):  # "in the disciplines listed below"
            lines = LISTED.sub(lambda m: f" in {listed_disciplines} ", lines, count=1)
        own_fields = " ".join(text for owner, text in fields if owner is p)
        needs = needs_of(lines, name, [x for x in experience if x.strip(" -–")], own_fields)
        shown = "\n".join([*(x for x in education if not NOT_SHOWN.match(x)), *(f"Experience: {x}" for x in experience if x.strip(" -–") and x not in education)])
        if any(c["need"] == "details" for clause in needs for way in clause for c in way) and row["qual"].strip():
            # Nothing usable in the article: the listing's own short list ("Any Graduate, MCA") can still rule a post out.
            if not is_summary(row["qual"]):
                needs += read_needs(re.sub(r"\s*,\s*", " OR ", row["qual"]), name)
            shown = shown or f"Listed as: {row['qual']}"
        age_lines = [x if re.search(r"(?i)year|age|born", x) else f"Maximum age {x} years" for x in p["age"]]
        own_date = " ".join(x for x in age_lines if days_in(x))
        age = read_age(age_lines, own_date or as_on, name) or read_age(page_age, as_on, name)
        if not age and no_age_limit:
            age = {"none": True}
        records.append(post_record(name.split(TWIN)[0], p["total"] if p["total"] is not None else total if single else None, shown, age, needs))
    give_seats(records, seats_from([t for _, t in tables]))
    add_missed(records, list(posts.all.values()), asked_elsewhere(placed, posts, owners_of))

    conditions += [v for k, v in overview.items() if re.search(r"who can|eligib|domicile|resident|nationality|language", k)]
    everyone = "\n".join(conditions)
    local = residents_only(everyone)
    spoken = [x for x in re.findall(rf"(?i)(?:knowledge|proficien\w+|fluen\w+|read,? (?:and )?write|speak)[^.;\n|]{{0,60}}?\b({LANGUAGES})\b", everyone) if x.lower() not in ("hindi", "english", "devnagari", "devanagari")]
    height = male_height(everyone)
    uniformed = [r for r in records if UNIFORMED.search(r["name"])]
    for r in records:
        if local:
            r["needs"].append([[{"need": "residents", "text": local}]])
        for language in dict.fromkeys(x.lower() for x in spoken):
            r["needs"].append([[{"need": "language", "name": language}]])
        if height and (r in uniformed or not uniformed) and not any(c["need"] == "physical" for cl in r["needs"] for alt in cl for c in alt):
            r["needs"].append([[{"need": "physical", "height": height, "text": f"Height {height} cm"}]])

    nature = known("job type", "mode of appointment", "nature of", "contract term", "tenure", "recruitment type", "post classification", "engagement")
    headline = "\n".join([title, row["post"], nature, " ".join(p["name"] for p in records), *intro[:3]])
    closed = closed_to(headline)
    closes = max(days_in(row["last"])[:1] + [(listing.get("validThrough") or "")[:10]]) if days_in(row["last"]) else ((listing.get("validThrough") or "")[:10] if re.search(r"\d", row["last"]) else "")
    exact = days_in(known("last date to apply", "last date", "application last date", "closing date", "online application last date", "walk in date"))
    if exact:
        closes = max(exact)
    opens = (days_in(known("application start", "online application start", "start date", "starting date", "apply online start", "opening date", "online application starts")) or [""])[0]
    if re.search(r"(?i)not announced|to be announced|yet to", known("last date to apply", "last date") or ""):
        closes = ""
    salary = known("salary", "pay scale", "pay level", "starting basic pay", "pay", "remuneration", "stipend", "consolidated pay")
    if len(salary) > 90:
        salary = ""
    kind = ("Apprentice" if re.search(r"(?i)apprentic", title + row["post"]) else "Contract" if CONTRACT.search(f"{title} {row['post']} {nature}") or all(CONTRACT.search(r["name"]) for r in records)
            or re.search(r"(?i)\b(?:contract(?:ual)?|temporary|project) (?:basis|period|post|position|engagement)|purely temporary|on contract\b", " ".join(intro[:3])) else "Regular")
    by_kind(records, kind, "\n".join(b[1] if b[0] in ("p", "li") else "\n".join(" | ".join(r) for r in b[1]) for _, b in placed))
    useful = {"apply": "", "notification": "", "website": ""}
    for label, text, url in links(root):
        if re.search(r"freejobalert|whatsapp|t\.me|telegram|instagram|facebook|youtube|play\.google|apple\.com|twitter|//x\.com|google\.com/pref|news\.google|reddit|mailto|onlinesbi|sbicollect", url):
            continue
        what = f"{label} {text}".lower()
        if "notification" in what or "advertisement" in what:
            useful["notification"] = useful["notification"] or url
        elif re.search(r"apply|registration|application|login", what):
            useful["apply"] = useful["apply"] or url
        elif "website" in what or "official" in what:
            useful["website"] = useful["website"] or url
    useful["website"] = useful["website"] or (listing.get("hiringOrganization") or {}).get("sameAs", "")
    fee = next((money(re.split(r"(?i)general|unreserved|\bur\b|all candidates", v, maxsplit=1)[-1]) for k, v in overview.items() if "fee" in k and "last" not in k), "")
    if re.search(r"(?i)\bno\b[^.]{0,25}fee|\bnil\b", " ".join(v for k, v in overview.items() if "fee" in k)):
        fee = "Free"
    mode = known("application mode", "apply mode", "apply by", "mode of application")
    return {"title": re.sub(r"\s*[–-]\s*[\d,]+ Posts?$", "", row["post"]).strip() or tidy_title(title), "org": org, "type": kind,
            "closed_to": closed, "caution": closed_to(everyone) if single and not closed else "",
            "opens": opens, "closes": closes, "exam": "", "fee": fee, "salary": salary.replace("\n", " "), "location": short(known("job location", "place of posting", "location").replace("\n", " "), 80),
            "mode": "Walk-in" if re.search(r"(?i)walk", mode + title) else "Offline" if re.search(r"(?i)offline|post\b|hand", mode + title) else "Online", "links": useful, "posts": records}


# ----------------------------------------------------------------------------- run

_GATE = threading.Semaphore(3)


def fetch(url, tries=4):
    """One polite GET: three requests at a time, a short rest after each, and retries."""
    for attempt in range(tries):
        try:
            with _GATE:
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
                with urllib.request.urlopen(request, timeout=40) as r:
                    body = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        body = gzip.decompress(body)
                time.sleep(0.3)
            return body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if (e.code < 500 and e.code != 429) or attempt == tries - 1:
                raise
        except OSError:
            if attempt == tries - 1:
                raise
        time.sleep(5 * (attempt + 1))


def list_freejobalert(page):
    """Rows of the "latest notifications" page, one per article."""
    rows, seen, section = [], set(), ""
    clean = lambda s: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()
    page = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", page)
    for m in re.finditer(r"(?s)<h[1-4][^>]*>(.*?)</h[1-4]>|<tr[^>]*>(.*?)</tr>", page):
        if m.group(1) is not None:
            section = clean(m.group(1))
            continue
        cells = [clean(c) for c in re.findall(r"(?s)<t[dh][^>]*>(.*?)</t[dh]>", m.group(2))]
        url = next(iter(re.findall(r'href="([^"]+)"', m.group(2))), "")
        if len(cells) == 7 and "/articles/" in url and url not in seen:
            seen.add(url)
            rows.append({"section": section, "posted": cells[0], "board": cells[1], "post": cells[2], "qual": cells[3], "last": cells[5], "url": url})
    return rows


# Qualifications in the listing that this site's reader could have; the rest are not opened at all.
WANTED = re.compile(r"(?i)\b(?:10th|12th|intermediate|graduate|any graduate|any bachelors? degree|b\.tech/b\.e|bca|8th|7th|6th|5th|4th|other|professional degree)\b")
UNWANTED_POST = re.compile(r"(?i)\b(?:professors?|faculty|nurs\w+|medical officers?|doctors?|residents?|surgeons?|physicians?|chief|director|general manager|gm\b|vice president|consultants?|physiotherap\w+|pharmacists?|radiolog\w+|anganwadi|ayah|asha|cooks?|drivers?|teachers?|tgt|pgt|prt|principal|anaesthe\w+|dentists?|veterinar\w+)\b")


def worth_opening(row, today):
    days = days_in(row["last"])
    if days and days[0] < today:
        return False
    qualifications = re.sub(r"(?i)post graduate", "", row["qual"])
    if row["qual"].strip() and not WANTED.search(qualifications):
        return False
    names = [n for n in re.split(r",| and |/", re.sub(r"\s*[–-]\s*[\d,]+ Posts?$", "", row["post"])) if n.strip()]
    return not (names and all(UNWANTED_POST.search(n) for n in names) and not re.search(r"(?i)\bmore\b|various|other", row["post"]))


def could_suit(post, keep):
    """False when every way into the post needs something the site's reader is not expected to have."""
    for clause in post["needs"]:
        ways = []
        for alternative in clause:
            ok = True
            for c in alternative:
                if c["need"] in ("higher", "course", "group") or c == {"need": "gender", "name": "female"}:
                    ok = False
                elif c["need"] == "degree" and not (c["kind"] in keep["kinds"] and set(c["in"]) & set(keep["subjects"])):
                    ok = False
            ways.append(ok)
        if ways and not any(ways):
            return False
    return True


def day_gap(a, b):
    try:
        return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    except ValueError:
        return 0 if a == b else 99


COMMON_WORDS = set("the and of for in to post posts online form recruitment limited ltd company india indian national various state commission board corporation department government govt other more all institute university service services centre center".split())


def words_in(*texts):
    return {w for w in key_of(" ".join(texts)).split() if len(w) > 1 and w not in COMMON_WORDS and not w.isdigit()}


def same_employer(name, other):
    """True when the shorter of two employers' names is mostly inside the longer: "HPPSC" and "Himachal Pradesh Public Service Commission (HPPSC)"."""
    a, b = words_in(name), words_in(other)
    if not a or not b or len(a & b) / min(len(a), len(b)) < 0.6:
        return False
    if min(len(a), len(b)) > 1:
        return True
    # One telling word, maybe only a city ("Lucknow University", "Lucknow Passport Office"): the ordinary words must agree too.
    plain = {"the", "of", "limited", "ltd", "company", "corporation", "india", "indian"}
    fewer, more = sorted((set(key_of(name).split()) - plain, set(key_of(other).split()) - plain), key=len)
    return len(fewer & more) / len(fewer) > 0.5


def row_matches(row, job):
    """A FreeJobAlert listing row that may be the same opening as a SarkariResult job."""
    days = days_in(row["last"])
    return bool(days) and day_gap(days[0], job["closes"]) <= 10 and same_employer(row["board"], f"{job['org']} {job['title']}")


def same_opening(a, b):
    """How sure it is that two listings are the same opening, 0 to 1."""
    initials = re.search(r"\(([A-Z][A-Za-z&-]{2,9})\)", b["org"])  # "DRDO ARDE Apprentice" and "Armament Research ... Establishment (ARDE)"
    named = bool(initials) and a["closes"] == b["closes"] and initials.group(1).lower() in key_of(a["title"]).split()
    if day_gap(a["closes"], b["closes"]) > 10 or not (named or same_employer(b["org"], f"{a['org']} {a['title']}")):
        return 0
    if a["total"] and a["total"] == b["total"]:
        return 1
    title_a = words_in(a["title"], *(p["name"] for p in a["posts"])) - words_in(b["org"])
    title_b = words_in(b["title"], *(p["name"] for p in b["posts"])) - words_in(a["org"])
    return len(title_a & title_b) / max(1, min(len(title_a), len(title_b)))


def merge(first, second):
    """Attaches to each job of the first site the same opening on the second one. Returns the second site's other jobs."""
    left = list(second)
    for job in first:
        scored = [(same_opening(job, other), other) for other in left]
        score, twin = max(scored, key=lambda x: x[0], default=(0, None))
        if score < 0.6:
            continue
        left.remove(twin)
        job["other"] = {"source": twin["source"], "closes": twin["closes"], "closed_to": twin["closed_to"], "caution": twin["caution"],
                        "posts": [{k: v for k, v in p.items() if k != "education"} for p in twin["posts"]]}
        job["twin"] = twin
        for field in ("salary", "location", "fee", "exam", "opens"):
            job[field] = job[field] or twin[field]
        for k, v in twin["links"].items():
            job["links"][k] = job["links"][k] or v
    return left


def read_page(item, get):
    """Downloads and reads one listed opening -> (address, what to remember, problem)."""
    site, url, version, entry = item
    try:
        page = get(url)
    except Exception as e:
        return url, None, f"{type(e).__name__}: {str(e)[:100]}"
    try:
        job = read_sarkariresult(page, entry) if site == "sr" else read_freejobalert(page, entry)
    except Exception as e:  # one odd page must not stop the run
        return url, {"version": version, "job": None}, f"could not read: {type(e).__name__}: {str(e)[:100]}"
    if job:
        number_at_end = re.search(r"(\d+)/?$", url)
        job["id"] = f"sr-{entry['id']}" if site == "sr" else f"fja-{number_at_end.group(1) if number_at_end else key_of(url)[-60:]}"
        job["source"] = {"name": "SarkariResult" if site == "sr" else "FreeJobAlert", "url": url}
        job["section"] = entry.get("section", "")
        job["listed"] = (days_in(entry.get("posted", "")) or [str(entry.get("modified", ""))[:10]])[0]
    return url, {"version": version, "job": job}, ""


def is_open(job, today):
    """Still open, or announced with the last date to follow."""
    return bool(job) and (job["closes"] >= today if job["closes"] else job["opens"] > today)


def run(config_path, data_dir, get=fetch, pool=ThreadPoolExecutor):
    with open(config_path) as f:
        config = json.load(f)
    today = datetime.now(INDIA).date().isoformat()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    memory = load_json(os.path.join(data_dir, "govt-pages.json"), {})
    pages = memory.get("pages", {}) if memory.get("reader") == READER else {}
    budget, problems, listed, sources, started = config["max_pages_per_run"], 0, set(), [], time.time()

    def read_all(items):
        nonlocal budget, problems
        listed.update(item[1] for item in items)
        fresh = [i for i in items if pages.get(i[1], {}).get("version") != i[2]]
        log(f"  {len(items)} openings to look at, {len(fresh)} new or changed" + (f", {len(fresh) - budget} left for the next run" if len(fresh) > budget else ""))
        fresh = fresh[:budget]
        budget -= len(fresh)
        with pool(config.get("workers", 3)) as workers:
            for url, record, error in workers.map(partial(read_page, get=get), fresh):
                if record:
                    pages[url] = {**record, "found": pages.get(url, {}).get("found") or now}
                if error:
                    problems += 1
                    log(f"  page skipped: {url} ({error})")

    # SarkariResult first: FreeJobAlert's page for the same opening is always read too, as a second opinion.
    log("SarkariResult")
    try:
        index = []
        for n in range(1, config["index_pages"] + 1):
            index += json.loads(get(SR_INDEX.format(n)))
        found = [("sr", p["link"], p["modified"], p) for p in index
                 if re.search(r"(?i)online form|offline form|recruitment|apply|vacanc", p["title"]["rendered"]) and not NOT_A_JOB.search(html.unescape(p["title"]["rendered"]))]
        read_all(found)
        sources.append({"name": "SarkariResult", "url": "https://www.sarkariresult.com/", "ok": True, "listed": len(found)})
    except Exception as e:
        log(f"  failed ({type(e).__name__}: {str(e)[:120]})")
        sources.append({"name": "SarkariResult", "url": "https://www.sarkariresult.com/", "ok": False, "listed": 0})
    log("FreeJobAlert")
    try:
        rows = list_freejobalert(get(FJA_INDEX))
        if not rows:
            raise ValueError("no rows on the listing page")
        main_jobs = [p["job"] for url, p in pages.items() if "sarkariresult.com" in url and is_open(p["job"], today)]
        read_all([("fja", r["url"], f"{r['posted']} {r['last']}", r) for r in rows if worth_opening(r, today) or any(row_matches(r, j) for j in main_jobs)])
        sources.append({"name": "FreeJobAlert", "url": "https://www.freejobalert.com/", "ok": True, "listed": len(rows)})
    except Exception as e:
        log(f"  failed ({type(e).__name__}: {str(e)[:120]})")
        sources.append({"name": "FreeJobAlert", "url": "https://www.freejobalert.com/", "ok": False, "listed": 0})
    if not any(s["ok"] for s in sources):
        sys.exit("Neither site could be read - offline? Keeping the previous data.")

    # Forget pages that left a listing we could read, once they have closed.
    readable = {s["name"] for s in sources if s["ok"]}
    for url in list(pages):
        site = "SarkariResult" if "sarkariresult.com" in url else "FreeJobAlert"
        if url not in listed and site in readable and (site == "FreeJobAlert" or not is_open(pages[url]["job"], today)):
            del pages[url]

    jobs, checked = publishable(pages, config, today)
    write_compact(os.path.join(data_dir, "govt.json"), {"updated": now, "schedule": config["schedule"], "checked": checked, "sources": sources,
                                                        "official_sites": config["official_sites"], "jobs": jobs})
    write_compact(os.path.join(data_dir, "govt-pages.json"), {"reader": READER, "pages": pages})
    log(f"{checked} open government openings, {len(jobs)} published, {problems} pages skipped, {time.time() - started:.0f}s")


def publishable(pages, config, today):
    """The open jobs worth sending to the app, each opening once, and how many open ones there were in all."""
    settings, keep = Settings(config), config["keep_for"]
    by_site = {"SarkariResult": [], "FreeJobAlert": []}
    for url, page in pages.items():
        job = page["job"]
        if not is_open(job, today) or settings.not_government.search(f"{job['org']} {job['title']}"):
            continue
        place = settings.place(job["org"], f"{job['title']} {url if 'sarkariresult' in url else ''}", job["section"])
        by_site[job["source"]["name"]].append({**{k: v for k, v in job.items() if k != "section"}, "links": dict(job["links"]), "place": place,
                                               "sector": settings.sector(job["org"], job["title"], place), "found": page["found"],
                                               "total": sum(p["total"] or 0 for p in job["posts"]) or None})
    only_second = merge(by_site["SarkariResult"], by_site["FreeJobAlert"])
    checked, out = len(by_site["SarkariResult"]) + len(only_second), []
    for job in by_site["SarkariResult"] + only_second:
        twin = job.pop("twin", None)
        for candidate in (job, twin):  # when the first site's posts are all unsuitable, the second may list one that is not
            posts = [p for p in candidate["posts"] if could_suit(p, keep)] if candidate else []
            if posts and not candidate["closed_to"]:
                out.append({**candidate, "posts": posts})
                break
            if candidate and candidate["closed_to"]:
                break
    return sorted(out, key=lambda j: j["closes"] or "9999"), checked


def write_compact(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def main():
    parser = argparse.ArgumentParser(description="Collect open government jobs and what each one asks for.")
    parser.add_argument("--config", default=os.path.join(HERE, "govt_config.json"), help="settings (JSON)")
    parser.add_argument("--data", default=os.path.join(os.getcwd(), "data"), help="output folder")
    args = parser.parse_args()
    run(args.config, args.data)


if __name__ == "__main__":
    main()
