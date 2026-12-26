"""Reads dates and age limits out of government job postings.

    read_age(["Minimum Age : 21 Years", "Maximum Age : 37 Years for Male", "Maximum Age : 40 Years for Female"],
             "Age Limit as on 01/08/2026")
    -> {"min": [21], "max": [37], "on": "2026-08-01"}

Limits are for a candidate with no relaxation: numbers meant for women, reserved categories or
ex-servicemen are left out. "min" and "max" hold two numbers (lowest, highest) when the posting
gives several and does not say which one belongs to the post. Standard library only.
"""
import re
from datetime import date, timedelta

MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_MONTH = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DATE = re.compile(rf"(?i)\b(\d{{1,2}})\s*[/.-]\s*(\d{{1,2}})\s*[/.-]\s*(\d{{4}})\b"
                  rf"|\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)?[\s.,-]*{_MONTH}[\s.,-]*(\d{{4}})\b"
                  rf"|\b{_MONTH}\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b")


def days_in(text):
    """Every date in a text as YYYY-MM-DD, in order."""
    found = []
    for m in DATE.finditer(text or ""):
        if m.group(1):
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        elif m.group(4):
            d, mo, y = int(m.group(4)), MONTHS[m.group(5).lower()], int(m.group(6))
        else:
            d, mo, y = int(m.group(8)), MONTHS[m.group(7).lower()], int(m.group(9))
        try:
            found.append(date(y, mo, d).isoformat())
        except ValueError:
            continue
    return found


def _cut_off(text):
    """The first date in a text that can be an age cut-off (not the date of some old rule)."""
    today = date.today()
    near = (today - timedelta(days=550)).isoformat(), (today + timedelta(days=900)).isoformat()
    return next((d for d in days_in(text) if near[0] <= d <= near[1]), "")


_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70}
_ONES = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
_TEENS = {"fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
_WORDS = re.compile(rf"(?i)\b(?:({'|'.join(_TENS)})(?:[ -]({'|'.join(_ONES)}))?|({'|'.join(_TEENS)}))\b")


def _digits(m):
    return str(_TEENS[m.group(3).lower()] if m.group(3) else _TENS[m.group(1).lower()] + _ONES.get((m.group(2) or "").lower(), 0))


_YEARS = r"(?:\s*(?:years?|yrs?)\b\.?)?"
_RANGE = re.compile(rf"(?i)\b(\d{{2}})(?!\d){_YEARS}(?:\s+of age)?(?:\s+completed)?\s*(?:-|–|—|\bto\b|\bbut\b|\band\b)\s*(?:to\s+)?((?:below|under|less than)\s+)?(\d{{2}})(?!\d)\b(?={_YEARS}\s*(?:$|[^\w\s]|years?|yrs?|\(|of|as|for|\w))")
_NOT_AGE = re.compile(r"(?i)\b(?:level|grade|scale|no|sr|sl|items?|page|para|rule|clause|section|post code|code|batch|adv\w*)[- .:#]*(?:\d+(?:\s*(?:,|&|and|to|-)\s*\d+)*)\b|\b(?:group|gp|class|category|cat)[- ]*\d\b|\b\d+(?:st|nd|rd|th)\b|(?:\brs\.?|₹)\s*\d[\d,]*|\d+(?:\.\d+)?\s*%|\b\d{3,}\b")

# Who a number is for. A general candidate is any of these; the second list never is.
_GENERAL = re.compile(r"(?i)\b(?:general|gen|ur|unreserved|un-reserved|open|others?|male|males|men|man|all|both|each|every|om|gm|fresh|freshers?|direct|outsiders?|any|normal|common)\b")
_RESERVED = re.compile(r"(?i)\b(?:SC|ST|S\.C|S\.T|OBC|MBC|BC|EBC|PH|P\.?w\.?B?D|PwBDs?|PWDs?|MOBC|SEBC|DNC|SBC|VJ|NT|ESM|ex-?\s?service\w*|ex-?\s?s\b|ex-?agniveers?|agniveers?|widow\w*|divorc\w+|destitute|departmental|serving|in-?service|"
                       r"govt|government|employees?|females?|women|woman|girls|ladies|reserved|backward|disabled|disabilit\w*|handicapped|challenged|transgenders?|third gender|sports?\w*|categor(?:y|ies)[- ]?(?:1|i|2a|2b|3a|3b)|2A|2B|3A|3B|Cat|retired|freedom|minority|project affected|earthquake|part-?time|anshkalin|orphans?|domicile[sd]?)\b")
_FILLER = re.compile(r"(?i)\b(?:minimum|maximum|min|max|upper|lower|age|aged|ages|limit|limits|years?|yrs?|old|of|is|are|the|a|an|as|on|in|at|to|for|only|be|been|being|must|should|shall|may|can|will|not|no|less|more|than|exceed(?:ing|s)?|below|under|above|over|least|up|upto|within|"
                     r"between|attained|completed|complete|candidates?|applicants?|persons?|posts?|post-?wise|prescribed|date|closing|last|receipt|applications?|application|advertisement|notification|notice|interview|and|or|but|with|by|from|have|has|having|who|it|its|any|per|rules?|"
                     r"calculated|counted|reckoned|calculation|cut-?off|crucial|that|this|these|which|respective|submission|online|offline|appointment|engagement|joining|issue|publication|published|receiving|fixed|time|preferably|preferred|eligibility|criteria|required|requirement|"
                     r"wise|varies|depending|specific|general|gen|ur|unreserved|male|males|men|direct|recruits?|recruitment|na|nil|n|category|categories|if|also|been|reach|current|so|apply|relaxations?|relaxable|applicable|same|day|month|year|january|february|march|april|june|july|august|september|october|november|december)\b")


def _statements(line, heading):
    """The numbers in one line as (role, low/high value, who or which post it is for)."""
    text = _WORDS.sub(_digits, DATE.sub(" ", line))
    text = re.sub(r"\b([1-3])\(([AB])\)", r"\1\2", text)  # Karnataka's categories: 2(A) -> 2A
    text = re.sub(r"(?i)\b([BM])\.? ?Sc\b", r"\1 Science", text)  # not "SC"
    text = _NOT_AGE.sub(" ", text)
    text = re.sub(r"(?i)\bnot (?:be )?less than\b", "minimum", text)
    text = re.sub(r"(?i)\bnot (?:be )?(?:more|older|greater) than\b|\bnot (?:be )?(?:exceed\w*|above|over)\b|\bnot (?:have )?(?:been )?(?:completed|attained|crossed)\b", "maximum", text)
    text = re.sub(r"(\d{2})\s*\+\s*(\d{1,2})(?=\s*(?:years?|yrs?))", lambda m: str(int(m.group(1)) + int(m.group(2))), text)  # "35 + 5 years"
    text = re.sub(r"(?i)\([^()]*(?:relax|as per (?:the )?(?:rules?|norms|govt|government)|as applicable)[^()]*\)", " ", text)
    text = re.sub(r"(?i)\b\d+\s*(?:years?|yrs?)?\s*(?:of |age |upper )*relax\w*[^;|]*", " ", text)
    if re.match(r"(?i)\s*(?:age |upper age )?relax", text):
        return []
    text = re.sub(r"(?i)[,.]?\s*(?:with |and )?(?:the |an? |applicable |further |usual |necessary |category-?wise )*relax\w*[^;|]*", " ", text)
    text = re.sub(r"(?i)\b(higher|lower) limits? for[^;|.]*", " ", text)
    # "(General)" after a number says who it is for; a bracket with a number of its own is a piece of its own.
    text = re.sub(r"\(([^()]*)\)", lambda m: f" ; {m.group(1)} ; " if re.search(r"\b\d{2}\b", m.group(1)) else " " + re.sub(r"[,;|/&]|\band\b|\bor\b", " ", m.group(1)) + " ", text)
    text = _RANGE.sub(lambda m: f"{m.group(1)}~{m.group(3)} years " if int(m.group(1)) < int(m.group(3)) else m.group(), text)
    text = re.sub(r"(?i)\bbetween\s+(\d{2})\s*(?:years?|yrs?)?\s*(?:and|to|-)\s*(\d{2})\b", r"\1~\2", text)
    category_wise = re.search(r"(?i)categor(?:y|ies)[- ]?wise|(?:by|per) category", text)
    out, role, first_label, group = [], None, "", ""
    for piece in re.split(r"([;|\n]|\.(?=\s|$)|,|/|&|\band\b|\bor\b|\bbut\b)", text):
        if re.fullmatch(r"[;|\n.,/&]|and|or|but", piece, re.I):
            if piece in ";|\n.":
                group = ""
            continue
        numbers = re.findall(r"\b(\d{2})(?:~(\d{2}))?\b", piece)
        numbers = [(int(a), int(b) if b else None) for a, b in numbers if 14 <= int(a) <= 80 and (not b or int(b) <= 80)]
        label = re.sub(r"[^\w\s&'.-]|\d+~?\d*", " ", _FILLER.sub(" ", piece))
        label = re.sub(r"\s+", " ", label).strip(" -.'&")
        if not numbers:
            if re.search(r"(?i)\bage\b.*\bfor\b|\bfor\b", piece) and label and not out:
                first_label = label  # "Age limit for Sub-Inspector:" before the numbers
            continue
        for low, high in numbers[:2]:
            before = piece[: piece.find(str(low))]
            if high:
                asked = "range"
            elif re.search(r"(?i)max|upper|exceed|below|under|within|up ?to|less than", before):
                asked = "max"
            elif re.search(r"(?i)min|at ?least|above|completed|attained|more than|lower|over\b", before):
                asked = "min"
            else:
                asked = role if role in ("min", "max") and out else None
            if high and re.search(r"(?i)\bmin", before) and not re.search(r"(?i)\bmax", before) and re.search(r"(?i)min\w*\W*age\b(?:\W*limit)?\W*$", before):
                asked = "min-range"  # "Minimum Age : 18-21 Years (Post Wise)"
            elif high and re.search(r"(?i)\b(?:max\w*|upper)\b", before):
                asked = "max-range"
            role = asked if asked in ("min", "max") else {"min-range": "min", "max-range": "max"}.get(asked, role)
            who = piece if _RESERVED.search(piece) or _GENERAL.search(piece) else group or heading or piece
            if re.match(r"(?i)\s*(?:for )?(?:fe)?(?:males?|men)\b|\s*(?:for )?(?:women|female)\b", before):
                group = before  # "Women: attained 18 years and not attained 25 years"
            if _RESERVED.search(who) and not _GENERAL.search(re.sub(r"(?i)\bfe-?male\b", "", _RESERVED.sub(" ", who))):
                continue
            out.append((asked, low, high, label or first_label or heading))
    for i, (first, second) in enumerate(zip(out, out[1:])):  # "21 years and maximum 45 years"
        if first[0] is None and second[0] == "max" and not first[2] and first[1] <= 25 and first[1] + 5 < second[1] and first[3] == second[3]:
            out[i] = ("min", *first[1:])
    if category_wise and len([o for o in out if not o[2]]) > 1:  # "37 / 40 / 42 Years, Category-Wise": the lowest is the general one
        out = [min((o for o in out if not o[2]), key=lambda o: o[1])]
        out = [("max", out[0][1], None, "")]
    return out


def _initials(name):
    return "".join(w[0] for w in re.findall(r"[a-z]+", name.lower()) if w not in ("of", "the", "and", "in", "for"))


def _is_for(label, post):
    """True when a label such as "Manager Post" or "JE" names this post."""
    words = [w for w in re.findall(r"[a-z0-9]+", label.lower()) if w not in ("post", "posts", "of", "the", "and", "in", "for", "other")]
    names = re.findall(r"[a-z0-9]+", post.lower())
    hits = sum(any(w == n or (len(w) > 3 and n.startswith(w[:5])) for n in names) for w in words)
    return bool(words) and (hits / len(words) >= 0.75
                            or any(len(w) > 1 and _initials(re.sub(r"\(.*", "", post)).startswith(w) for w in words[:1] if len(words) == 1))


def read_age(lines, as_on="", post=""):
    """Age limits for a general candidate for one post; {} when none is given."""
    age, heading, found = {}, "", []
    on = _cut_off(as_on)
    for line in dict.fromkeys(re.sub(r"\s+", " ", x).strip() for x in lines):
        born = re.search(r"(?i)\bborn\b|date of birth|\bdob\b", line)
        dates = days_in(line)
        births = [d for d in dates if d < f"{date.today().year - 13}"]
        if births and (born or len(dates) == 2 and dates[0] == births[0] < dates[1]):
            if len(dates) >= 2:
                first, last = min(dates[:2]), max(dates[:2])
                if age.get("born_from") not in (None, first) or age.get("born_to") not in (None, last):
                    age["varies"] = True  # different dates for different posts: keep the narrowest
                age["born_from"], age["born_to"] = max(first, age.get("born_from", first)), min(last, age.get("born_to", last))
            elif re.search(r"(?i)not (?:earlier|before)|on or after|after", line):
                age["born_from"] = births[0]
            elif re.search(r"(?i)not later|on or before|before", line):
                age["born_to"] = births[0]
        on = on or _cut_off(line)
        if not re.search(r"\b\d{2}\b", _NOT_AGE.sub(" ", _WORDS.sub(_digits, DATE.sub(" ", line)))):
            named = re.search(r"(?i)\bage\b.*?\b(?:only )?for\b(.*)", line)
            if named:  # a line of its own: "Age Limit for All Other Post"
                heading = re.sub(r"[^\w\s&]", " ", named.group(1)).strip()
            continue
        found += _statements(line, heading)
    general = [s for s in found if not s[3] or (_GENERAL.search(s[3]) and not _is_for(s[3], post))]
    named = [s for s in found if s not in general and _is_for(s[3], post)] if post else []
    if named:
        most = max(len(s[3].split()) for s in named)
        named = [s for s in named if len(s[3].split()) == most]
    lows, highs = [], []

    def add(statements):
        got_low, got_high = [], []
        for role, a, b, _ in statements:
            if role == "range":
                got_low.append(a), got_high.append(b)
            elif role == "min-range":
                got_low += [a, b]
            elif role == "max-range":
                got_high += [a, b]
            elif role == "min":
                got_low.append(a)
            else:
                got_high.append(a)
        return got_low, got_high

    for statements in (named, general, found):  # the post's own limit first, then everyone's, then whatever there is
        low, high = add(statements)
        lows, highs = lows or low, highs or high
    if not highs and len(set(lows)) > 1 and max(lows) >= 35:  # "Minimum Age : 18 ... Minimum Age : 40", a slip on the page
        lows, highs = [min(lows)], [max(lows)]
    if len(highs) == 1 and not named and any(re.search(r"(?i)post-? ?wise|by post|depending on the post", x) and re.search(rf"\b{highs[0]}\b", x) for x in lines):
        age["varies"] = True  # "Maximum Age : 45 Years (Post Wise)": 45 is the highest, this post's may be lower
    if lows:
        age["min"] = sorted({min(lows), max(lows)})
    if highs:
        age["max"] = sorted({min(highs), max(highs)})
    if age and on:
        age["on"] = on
    return age
