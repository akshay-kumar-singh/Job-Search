"""Turns the wording of a government job posting into conditions that can be checked one by one.

    read_needs("Bachelor Degree in Any Stream with 60% Marks OR CA")
    -> [[[{"need": "degree", "in": ["any"], "percent": 60}], [{"need": "higher", "name": "CA"}]]]

The result is a list of clauses. Every clause must be met; a clause is met by any one of its
alternatives; an alternative is met when all its conditions are. The web app does the checking,
because only the person's own browser knows their details.

The reading is deliberately strict: words that are not understood become an "unclear" condition,
so a posting is never called suitable on the strength of half a sentence.
Standard library only.
"""
import re

from webpage import short

# ----------------------------------------------------------------------------- subjects

# Words (any case) and abbreviations (exact case, so "IT" is not "it") for each subject.
SUBJECTS = {
    "computer": (r"computers?(?: *(?:&|and|/)? *(?:science|sciences|sci?\b\.?|engineering|engg?\b\.?|applications?|technology|information|it))*"
                 r"|comp\.? *(?:sc|engg?|sci)\b\.?|information (?:technology|science|systems?)|artificial intelligence"
                 r"|machine learning|internet of things|data (?:science|engineering|analytics)|software(?: engineering)?|cyber ?security|information security|(?:digital|cyber|computer) forensics?|informatics|quantum computing|cryptography|blockchain|cloud computing",
                 r"CSE?|IT|AI|ML|ICT|AIML|MIS|IoT|IOT"),
    "electronics": (r"electronics?(?: *(?:&|and|/) *(?:tele)?communications?(?: engineering)?)?|tele ?-?communications?"
                    r"|communications? engineering|communication", r"ECE?|E ?& ?C|E ?& ?TC?|ENTC|EXTC|E ?& ?I"),
    "electrical": (r"electricals?|electric|elec\.|power (?:engineering|electronics|systems?)", r"EEE?"),
    "instrumentation": (r"instrumentations?(?: *(?:&|and) *control)?", r"I ?& ?C"),
    "mechanical": (r"mechanical|mech\.|mechatronics|production|manufacturing|industrial(?: engineering)?|automobiles?|automotive|thermal|robotics|automation|control engineering", r"ME"),
    "civil": (r"civil|structural|construction(?: engineering)?|architectural engineering|geotechnical|water resources?|transportation", r"CE"),
    "chemical": (r"chemical(?: technology)?|petro ?-?chemicals?|petroleum|polymer|plastics?|paint|leather|ceramics?|rubber", r""),
    "metallurgy": (r"metallurg\w*|materials? (?:science|engineering)", r""),
    "mining": (r"mining|mine surveying", r""),
    "aerospace": (r"aero ?space|aeronautical|aviation|naval architecture|marine(?: engineering)?|ship ?building|avionics", r""),
    "textile": (r"textiles?(?: technology)?|handloom|garments?|fashion(?: design\w*)?", r""),
    "fire": (r"fire(?: *(?:&|and|/) *safety)?(?: engineering| engg\.?| fighting| technology)?|safety(?: *& *fire)?(?: engineering| engg\.?)?|industrial safety", r""),
    "food": (r"food (?:science|technology|processing)\w*(?: *(?:&|and) *technology)?|dairy(?: technology| science)?|nutrition|dietetics", r""),
    "biotech": (r"bio-? ?technol?gy|bio-? ?technology|bio-? ?medical(?: engineering)?|bio-? ?informatics|bio-? ?engineering|genetics|molecular biology", r""),
    "environment": (r"environment(?:al)?(?: *(?:science|sciences|engineering|studies))?|ecology|climate", r""),
    "agriculture": (r"agri\w*(?: *(?:science|sciences|engineering|engg\.?|statistics|economics|business))?|horticultur\w*|forestry|agro ?-?forestry|fisher\w*(?: science)?"
                    r"|sericulture|soil science|soil|plant \w+|veterinary(?: science)?|animal husbandry|natural farming|community science|agronomy|seed technology|entomology", r"AG|Ag|Agl|Agril"),
    "biology": (r"biolog\w+|botany|zoology|microbiology|life sciences?|bio-? ?chemistry|physiology|anatomy|ayurveda", r"PCB"),
    "geology": (r"geolog\w*|geo-? ?physics|geo-? ?sciences?|earth sciences?|hydrology|meteorology|oceanography|atmospheric sciences?", r""),
    "maths": (r"mathematics|maths?|math['’]?s", r""),
    "statistics": (r"statistic\w*|operations? research|demography|actuarial science", r""),
    "physics": (r"physics", r""),
    "chemistry": (r"(?:industrial |industry )?chemistry", r""),
    "science": (r"(?:natural |basic |applied |physical |pure )*sciences?(?: stream| subjects?)?|natural(?= ?(?:or|and|/|&|,) ?\w+ sciences?)", r""),
    "commerce": (r"commerce|account(?:s|ing|ancy)|finance|financial(?: management)?|taxation|banking|cost accounting|audit(?:ing)?|costing", r""),
    "economics": (r"economics?(?: development)?|econometrics", r""),
    "management": (r"management(?: studies)?|business(?: administration| development| management)?|marketing|human resources?(?: management)?|personnel(?: management)?"
                   r"|industrial relations?|labour(?: *(?:&|and) *social)? welfare|labour relations?|labour laws?|public administration|materials? management|supply chain|logistics|retail"
                   r"|office management", r"HRM?|PM|IR|LR"),
    "social": (r"social (?:work|welfare|sciences?|studies)|sociology|psychology|rural development|anthropology|gender studies|women studies|child development|CSR|public policy", r""),
    "arts": (r"arts?|humanities|history|geography|political science|philosophy|archaeolog\w+|ancient indian\w*|museology|culture|literature|public relations?|tourism", r""),
    "language": (r"english|hindi|sanskrit|urdu|bengali|bangla|marathi|gujarati|tamil|telugu|kannada|malayalam|odia|oriya|punjabi|assamese|maithili|nepali|konkani|persian|arabic|pali|linguistics|translation", r""),
    "fine art": (r"fine arts?|music|dance|drama\w*|theatre|painting|craft|applied arts?|sculpture|photography|film\w*|animation|graphics?(?: design)?|visual arts?|design(?:ing)?|printing(?: technology)?", r""),
    "forensic": (r"forensic(?: sciences?)?|criminology", r""),
    "home science": (r"home science|hotel management|hospitality|catering(?: technology)?|food (?:&|and) beverage\w*|culinary(?: arts?)?|cooking|house ?keeping", r""),
    "law": (r"laws?|legal|jurisprudence", r""),
    "medicine": (r"medicine|medical|surgery|dental|homoeopath\w*|homeopath\w*|unani|siddha|physiotherap\w*|occupational therapy|radio\w+|patholog\w+|optometry|ophthalm\w+|speech\w*|hearing|audiolog\w+"
                 r"|prosthetics?|dialysis|(?:allied |life )?health (?:sciences?|care)|laborator\w+(?: technolog\w+| techni\w+)?|public health|epidemiology|hospital\w*|dresser|para-? ?medical|sanitary inspector|health inspector|dental hygien\w+|anaesthesia|operation theatre|perfusion", r"MLT|OT"),
    "nursing": (r"nursing|nurses?|midwi\w+", r""),
    "pharmacy": (r"pharma\w*", r""),
    "education": (r"education|teaching|special education|physical education|sports?(?: science| coaching)?|yoga|guidance|counsell?ing", r""),
    "library": (r"library(?: *(?:&|and)? *(?:information)?(?: *sciences?)?)?", r""),
    "journalism": (r"journalism|mass ?-?communications?|mass media|mass comm\b\.?|media(?: studies)?|advertising", r""),
    "architecture": (r"architecture|town planning|urban planning|planning|interior design\w*|quantity survey\w*|surveying|survey|cartography|draughtsman\w*|draftsman\w*", r""),
}
ENGINEERING = {"computer", "electronics", "electrical", "instrumentation", "mechanical", "civil", "chemical", "metallurgy", "mining",
               "aerospace", "textile", "fire", "food", "biotech", "environment", "agriculture", "architecture"}
_SUBJECT = re.compile("|".join(
    f"(?P<s{i}>(?i:\\b(?:{words})(?![A-Za-z]))" + (f"|(?<![A-Za-z&.])(?:{caps})(?![A-Za-z&])" if caps else "") + ")"
    for i, (words, caps) in enumerate(SUBJECTS.values())))
_SUBJECT_NAMES = list(SUBJECTS)


def subjects_in(text):
    """Subject codes named in a text, in order: "Computer Science / IT" -> ["computer"]."""
    return list(dict.fromkeys(_SUBJECT_NAMES[int(m.lastgroup[1:])] for m in _SUBJECT.finditer(text or "")))


# ----------------------------------------------------------------------------- what a posting can ask for

LANGUAGES = ("hindi|english|sanskrit|urdu|bengali|bangla|marathi|gujarati|tamil|telugu|kannada|malayalam|odia|oriya|punjabi|assamese|maithili|nepali|konkani"
             "|manipuri|mizo|khasi|garo|bodo|santhali|dogri|kashmiri|bhoti|chhattisgarhi|haryanvi|rajasthani|devnagari|devanagari")


def _q(need, **data):
    return {"need": need, **data}


# Qualifications, tried in this order at each position in the text. (?i:...) ignores case; the rest is exact.
QUALIFICATIONS = [
    (r"(?i:ph\.? ?d\b\.?|doctora\w+(?: degrees?)?|d\. ?litt\b\.?|post[- ]?doctoral\w*)|DM\b|D\. ?M\b\.?|M\.?Ch\b\.?", _q("higher", name="PhD")),
    (r"(?i:(?:p\.? ?g\.?|post[- ]?graduat\w*) ?-?(?:degree ?/ ?)?diploma)|PGD[A-Z]*\b|PGPM?\b|PGDip\b", _q("higher", name="PG diploma")),
    (r"(?i:chartered accountan\w+|cost(?: (?:and|&) management)? accountan\w+|company secretar\w+(?:ship)?|actuar(?:y|ies)|cfa\b|frm\b)"
     r"|(?:(?<![A-Za-z])(?:CA|ICWAI?|CMA|ICAI|ICMAI|ICSI|ACS|FCS|FCA|ACA)(?![A-Za-z])(?: ?-? ?(?i:inter(?:mediate)?|final))?)(?: ?[/,] ?CS(?![A-Za-z]))?",
     _q("higher", name="CA, CS or CMA")),
    (r"(?i:master['’]?s?['’]?(?: of [a-z]+(?: [a-z]+)?)?(?: degrees?)?|post[- ]?graduat\w+(?: degrees?)?|post[- ]?graduate)"
     r"|(?<![A-Za-z])(?:P\.? ?G\.?(?: (?i:degree))?|M\. ?A\b\.?|MA\b|(?i:M\.? ?Sc\b\.?|M\.? ?Com\b\.?|M\.? ?Tech\b\.?|M\.? ?Phil\b\.?)|M\. ?E\b\.?|ME\b|M\.? ?Ed\b\.?|M\.? ?P\.? ?Ed\b\.?|M\.? ?Lib\w*\.?|M\.? ?Li\.?Sc\b\.?"
     r"|M\.? ?Pharma?\b\.?|MSW\b|M\.S\.W\b\.?|MCA\b|M\.C\.A\b\.?|MBA\b|M\.B\.A\b\.?|MMS\b|MPH\b|MPT\b|MOT\b|MD\b|M\. ?D\b\.?|(?:MS\b|M\. ?S\b\.?)(?! ?-? ?(?:CIT|Office|OFFICE|Word|Excel|Power|Access|Windows|Project|SQL|Teams|Outlook)\b)|DNB\b|D\. ?N\. ?B\b\.?|LL\. ?M\b\.?|LL ?M\b(?= ?(?:$|[/,.;)]|(?i:degree|in law|with|from)))|MFA\b|MHA\b|MHM\b|M\.? ?Des\b\.?|M\.? ?Arch\b\.?|M\.? ?Plan\b\.?|MDS\b|M\.? ?V\.? ?Sc\b\.?|MCM\b|MBBS ?\+ ?MD)",
     _q("higher", name="Master's degree")),
    (r"(?i:b\.? ?ed\b\.?|b\.? ?p\.? ?ed\b\.?|d\.? ?p\.? ?ed\b\.?|c\.? ?p\.? ?ed\b\.?|d\.? ?el\.? ?ed\b\.?|b\.? ?-?el\.? ?-?ed\b\.?|d\.? ?ed\b\.?|btc\b|lttc\b|l\.t\.|ntt\b|dpse\b|c\.?t\.? ?\(nursery\)|c?tet\b|uptet\b|stet\b)"
     r"|LT(?: (?i:degree|training|grade))?(?![A-Za-z])|(?i:nursery teacher\w*(?: training| education)?|teacher training|bachelor (?:degree )?(?:in|of) (?:physical )?education)",
     _q("course", name="B.Ed or another teaching qualification")),
    (r"(?i:m\.? ?b\.? ?b\.? ?s\b\.?|b\.? ?d\.? ?s\b\.?|b\.? ?a\.? ?m\.? ?s\b\.?|b\.? ?h\.? ?m\.? ?s\b\.?|b\.? ?u\.? ?m\.? ?s\b\.?|b\.? ?v\.? ?sc\b\.?(?: ?(?:&|and) ?a\.?h\.?)?|bpt\b|bot\b|bmlt\b|dmlt\b|gnm\b|dgnm\b|anm\b|auxiliary nurse\w*|b\.? ?pharma?\b\.?|d\.? ?pharma?\b\.?"
     r"|b\.? ?sc\.? ?\(? ?(?:hons\.? )?nursing\)?|(?:para-? ?medical|nursing assistant|first aid|dresser|sanitary inspector|health inspector|dialysis|x-?ray|ecg)[a-z ]{0,30}(?:certificate|course|training|diploma)(?: course)?|bachelor (?:degree )?(?:in|of) (?:dental|medicine|nursing|pharmacy|physiotherapy|occupational|ayurved\w*|veterinary|audiology)[a-z ]*)", _q("course", name="a medical qualification")),
    (r"(?i:ll\.? ?b\b\.?|bachelor (?:degree )?(?:in|of) laws?|(?:degree|graduat\w+) (?:in|of) law|law degree|integrated ll?b)", _q("degree", kind="law", **{"in": ["law"]})),
    (r"(?i:(?:\d|one|two|three)[- ]?years? )?(?i:(?:engineering |polytechnic |regular |full[- ]time )*diplomas?(?: (?:holders?|passed|course|degree))?)|\bPTDC\b|\bDCE\b|\bDME\b|\bDEE\b", _q("course", name="a diploma")),
    (r"(?<![A-Za-z])(?:I\. ?T\. ?I\b\.?|ITIs?\b|N\. ?T\. ?C\b\.?|NTC\b|NAC\b|NCVT\b|SCVT\b|NCVET\b|STC\b|AITT\b|COPA\b)|(?i:national (?:trade|apprentice\w*) certificate|(?:two|2)[- ]years? \w+ trade certificate|trade certificate|wireman certificate|vocational certificate)",
     _q("course", name="an ITI certificate")),
    (r"(?i:b\.? ?e\.? ?(?:/|or|,|&) ?b\.? ?-?tech\b\.?(?: ?(?:/|or|,) ?b\.? ?sc\.? ?\(? ?(?:engineering|engg?)\.? ?\)?)?|b\.? ?tech\b\.?(?: ?/ ?b\.? ?e\b\.?)?|b\.sc\.? ?\(? ?(?:engineering|engg)\.? ?\)?"
     r"|(?:bachelor['’]?s?['’]?|graduate)(?: degree)?(?: (?:in|of))? (?:engineering|technology|engg)\b\.?(?: ?(?:/|or|&|and) ?technology)?(?: degree)?|(?:engineering|engg\.?|technology) (?:degree|graduates?)"
     r"|degree in (?:engineering|technology)(?: ?(?:/|or|&|and) ?technology)?|graduate engineers?|amie\b)|(?<![A-Za-z.])B\. ?E\b\.?|(?<![A-Za-z.])BE\b", _q("degree", kind="btech", **{"in": ["engineering"]})),
    (r"(?i:b\.? ?c\.? ?a\b\.?|bachelor (?:degree )?(?:in|of) computer applications?)", _q("degree", kind="bca", **{"in": ["computer"]})),
    (r"(?i:b\.? ?com\b\.?|bachelor (?:degree )?(?:in|of) commerce(?: \(?b\.? ?com\b\.?\)?)?)", _q("degree", kind="bcom", **{"in": ["commerce"]})),
    (r"(?i:b\.? ?b\.? ?a\b\.?|bbm\b|bms\b|b\.? ?h\.? ?m\b\.?|bhmct\b)", _q("degree", kind="bba", **{"in": ["management"]})),
    (r"(?i:b\.? ?s\.? ?w\b\.?)", _q("degree", kind="bsw", **{"in": ["social"]})),
    (r"(?i:b\.? ?lib\w*\.?(?: ?\.? ?i?\.?sc\b\.?)?|b\.? ?l\.? ?i\.? ?s\.? ?c?\b\.?|bachelor (?:degree )?(?:in|of) library[a-z &]*)", _q("degree", kind="blib", **{"in": ["library"]})),
    (r"(?i:b\.? ?arch\b\.?|b\.? ?plan\b\.?|b\.? ?des\b\.?|b\.? ?f\.? ?a\b\.?|b\.? ?voc\b\.?|bachelor (?:degree )?(?:in|of) (?:architecture|planning|design|fine arts?)|bjmc\b|bmc\b)", _q("degree", kind="other", **{"in": ["architecture"]})),
    (r"(?i:b\.? ?sc\b\.?|bachelor (?:degree )?(?:in|of) science)(?i: ?\(? ?hons\.? ?\)?)?", _q("degree", kind="bsc", **{"in": ["science"]})),
    (r"(?<![A-Za-z.])(?:B\. ?A\b\.?|BA\b)|(?i:bachelor (?:degree )?(?:in|of) arts?)", _q("degree", kind="ba", **{"in": ["arts"]})),
    (r"(?i:(?:bachelor['’]?s?['’]?|integrated(?: dual)?|dual|graduat(?:e|ion))(?: ?/ ?graduat(?:e|ion))?(?: (?:level|passed))? ?degrees?|bachelor['’]?s?['’]?|graduat(?:es?|ion|ed)|(?:university |recogni[sz]ed |relevant )?degrees?(?: holders?)?|any degree)",
     _q("degree", kind="", **{"in": []})),
    (r"(?i:(?:class |std\.? )?10 ?\+ ?2(?: (?:level|system|pattern))?(?: ?[/(]? ?(?:intermediate|class 12(?:th)?|12th)\)?)?|(?:(?:class |std\.? )12(?:th)?|12 ?-?th)\b(?: (?:standard|std|class|level))?(?: ?[/(] ?intermediate\)?)?|intermediate(?: ?[/(] ?(?:class )?(?:12th|10 ?\+ ?2)\)?)?"
     r"|(?:higher|senior|sr\.?) secondary(?: (?:school )?certificate)?(?: \(?h\.?s\.?c\.?\)?)?|plus two|puc\b|pre[- ]university)|\bH\.?S\.?C\b\.?|\bHSSC\b|(?i:class )?\bXII(?:th)?\b", _q("class12")),
    (r"(?i:(?:class |std\.? )?10 ?-?th\b(?: (?:standard|std|class|level))?(?: ?[/(] ?(?:matric\w*|high school|ssc|s\.?s\.?l\.?c\.?)\)?)?|class 10\b|matric(?:ulat\w+)?\b|metric(?:ulat\w+)?\b|high ?school|(?<!higher )(?<!senior )secondary(?: school)?(?: (?:leaving )?certificate)?|madhyamik)"
     r"|\bS\.?S\.?L\.?C\b\.?|\bSSC\b|\bS\. ?S\. ?C\b\.?|(?i:class )?\bX(?:th)?\b(?!\w)", _q("class10")),
    (r"(?i:(?:class |std\.? )?0?(?:[4-9])(?:th|rd) ?(?:standard|std|class|pass\w*|grade)?\b|class 0?[4-9]\b|(?:five|eight|seven)(?:th)? class|middle (?:school|class)|class (?:v|vi|vii|viii)\b|viii(?:th)?(?: (?:standard|std|class))?\b|\bvth\b)", _q("class8")),
    (r"(?i:literate|able to read and write|no (?:formal )?(?:educational )?qualification|read and write)", _q("class8")),
]
# Certificates, scores and skills asked for next to a qualification.
EXTRAS = [
    (r"(?i:\bccc\b\+?(?: (?:exam|certificate|computer certificate))*|course on computer concepts?)", _q("cert", name="ccc")),
    (r"(?i:doeacc|nielit)?[\s'‘’“”\"]*\b[OA]['’”\" ]* ?(?i:level)(?: ?(?:/|or) ?A ?(?i:level))?(?i: (?:certificate|diploma|exam|issued by the doeacc society))*|(?i:\bdoeacc\b(?: society)?)", _q("cert", name="olevel")),
    (r"(?i:\bdca\b|(?:\d+|six|three|one) ?-?(?:months?|years?)'? (?:proficiency |basic )?(?:computer|certificate)[a-z ]*(?:certificate|course|computer\w*)|(?:certificate|diploma) (?:course )?in computer(?: applications?| science| operations?)?|\bms-? ?cit\b(?: (?:certificate|exam\w*|course))?|computer (?:certificate|diploma|course)|basic computer (?:course|certificate))",
     _q("cert", name="computer-course")),
    (r"(?i:valid )?(?:\bGATE\b[\s\-/–]*(?:(?:20\d\d|(?i:or)|[/,&\s–-])+)?(?i:(?: ?(?:score ?-?card|scores?|qualified|exam\w*|paper))*))", _q("cert", name="gate")),
    (r"(?:UPSSSC )?PET(?: 20\d\d)?(?i: (?:score ?card|scores?|qualified|exam))", _q("cert", name="upsssc-pet")),
    (r"(?:UGC[- ]?|CSIR[- ]?|UGC-CSIR )?\b(?:NET|SLET|SET|JRF)\b(?:[\s/,-]+(?:NET|SLET|SET|JRF)\b)*(?i:(?: (?:qualified|exam))*)|(?i:national[- ](?:level )?eligibility (?:test|exam)\w*(?:/ ?exam\w*)?|national[- ]level (?:exam\w*|tests?)|(?:csir|ugc|icmr|dbt|dst)[- /]*(?:net|jrf|fellowship))", _q("cert", name="net")),
    (r"(?i:short ?-?hand(?: speed)?(?: (?:in )?(?:hindi|english))?[^.;\n]*?(?:\d+ ?(?:wpm|w\.p\.m\.?|words)[a-z ]*)?|steno\w*[^.;\n]*?(?:\d+ ?(?:wpm|w\.p\.m\.?|words)[a-z ]*)?)(?=[.;\n]|$|(?i: and| with|,))", _q("cert", name="shorthand")),
    (r"(?i:(?:computer |hindi |english |and |& |or |/ |with |knowledge of |skill in )*(?:typing|type ?-?writing|key ?-?depressions?|data entry speed|speed of not less than|w\.?p\.?m\b)(?:(?!short ?-?hand|steno)[^.;\n])*)", _q("typing")),
    (r"(?i:(?:valid |possess\w* |must have |having |should have |a )*(?:heavy|hmv|htv|transport|lmv ?(?:&|and|/) ?hmv)[a-z &/()]*(?:driving )?licen[cs]es?(?: required)?)", _q("cert", name="licence-heavy")),
    (r"(?i:(?:valid |possess\w* |must have |having |should have |a |light motor vehicles? |\(?lmv\)? |motor ?-?cycle |two ?-?wheeler |car )*driving licen[cs]es?(?: for [a-z ]+)?(?: required)?|\(?lmv\)? licen[cs]e|light motor vehicle(?: \(lmv\))? licen[cs]e)", _q("cert", name="licence")),
    (r"(?i:regist(?:ration|ered)[^.;\n]*(?:council|bar|tribunal|nurse|pharmac\w+|indian medicine|homoeopath\w+|medical)[^.;\n]*|enrol(?:l?ed|ment)[^.;\n]*(?:bar council|advocate|register)[^.;\n]*|pharmacist registration(?: required)?|bar council[^.;\n]*)", _q("course", name="a professional registration")),
    (r"(?i:(?:commercial |current |valid |airline |helicopter |transport )*pilot'?s? licen[cs]es?[^.;\n]*|\binstrument rating\b|(?:total )?flying experience[^.;\n]*)|\b(?:CPL|CHPL|ATPL)\b", _q("course", name="a pilot licence")),
    (r"(?i:(?:khel ratna|dronacharya|arjuna) award\w*|\bawardees?\b|olympi\w+|represented india[^.;\n]*)", _q("course", name="a sports award")),
    (r"(?i:certifi(?:ed|cate) (?:training )?(?:course )?(?:in|of) (?!computer|any\b|the\b|typing|a\b|proficiency)[a-z][a-z /&-]{3,60}|(?:certified|certificate) course (?:in|of) (?!computer)[a-z][a-z /&-]{3,60})", _q("course", name="a certificate course")),
    (r"(?i:employment (?:exchange )?registration|registered (?:in|with|at) (?:the )?employment exchange|(?:registration (?:on|with|in) (?:the )?)?se[wv]a ?yojan\w*[^.;\n]*)", _q("cert", name="employment-exchange")),
    (r"NCC(?: ?[‘'“\"]?[ABC]['’”\"]?)?(?i: certificate)?(?i:(?! not))", _q("cert", name="ncc")),
    (r"(?i:\btally\b(?: (?:erp|prime)[ 0-9.]*)?)", _q("cert", name="tally")),
]
# A knowledge of computers, Hindi or English: fine for someone who has them, so they are kept as their own kinds.
KNOWLEDGE = [
    (r"(?i:(?:good |working |basic |sound |adequate |must have |having |should have |proficien\w+ (?:in|with) |knowledge of |skills? in |familiarity with )*(?:the )?(?:(?:m\.?s\.?|microsoft)[- ]?(?:office|word|excel|power ?point)\b(?: package| suite| tools)?|excel\b|word processing|spread ?-?sheets?|internet|e-?mail)(?:[ ,/&]*(?:and )?(?:ms[- ]?)?(?:office|word processing|word|excel|power ?point|spread ?-?sheets?|internet|e-?mail|tools))*"
     r"|(?:good |working |basic |sound |adequate )*knowledge (?:of|in) (?:the )?(?:computers?(?: applications?| operations?| usage)?|IT\b|data entry)(?: works?)?(?:,? \(?[^).;\n]{0,40}(?:office|excel|word|internet)(?: package| suite| tools)?\)?)?|computer (?:operations? |applications? |proficiency )?(?:knowledge|literacy|literate|proficiency|savvy|skills?|awareness|operations?|applications?)(?:/proficiency)?(?: (?:viz\.?|such as|like|including)[^.;\n]*)?|(?:proficien\w+|conversant|experience|ability|able) (?:in|with|to) (?:the )?(?:use (?:of )?|using |operat\w+ |work(?:ing)? (?:on|with) (?:a |the )?)?computers?(?: applications?)?|computer literate)",
     _q("computer")),
    (rf"(?i:(?:(?:good|working|basic|sound|adequate|proper|sufficient) )*(?:knowledge|proficien\w+|command|fluency|fluent|(?:ability|able) to (?:read|speak|write|converse|communicate|understand)[a-z, ]*?) (?:of|in|over|on)? ?(?:the )?(?:reading, writing and speaking )?(?:(?:{LANGUAGES})(?:[ ,/&]+(?:and |or )?)?)+(?: languages?)?(?: is (?:mandatory|essential|required|compulsory|must))?)", "language"),
    (r"(?i:(?:knowledge|proficien\w+|fluency|command) (?:of|in|over) (?:the )?(?:local|regional|state|official) languages?(?: of the state)?|local language)", _q("language", name="local")),
]
PHYSICAL = re.compile(r"(?i)\b(?:height|chest|weight|running|race|run|km|metre|meter|jump|cricket ball|shot ?put|pull ?-?ups?|chin(?:n?ing|\s?-?ups?)|push ?-?ups?|ditch|beam|rope|physical (?:test|standard|eligib\w+|measurement|efficiency)|pet details|pst|sand ?bag|zig ?-?zag|eye ?sight|vision)\b")

# ----------------------------------------------------------------------------- tidying the text

BOILERPLATE = re.compile(
    r"(?im)^[^\n]*\b(?:(?:more|other|full|complete) (?:eligibility )?details?|kindly read|read the (?:full )?notification|for more|check page|click here|as mentioned in the notice)\b[^\n]*$"
    r"|(?:kindly |please )?(?:must )?(?:read|see|refer|check) (?:the )?(?:full |official |detailed )?(?:notification|advertisement|information brochure|brochure)[^\n.]*"
    r"|(?m:^)[^\n.]*\b(?:with|holding|having) (?:the |a |an )?listed\b[^\n.]*\b(?:can|may) apply\b[^\n.]*"
    r"|[^\n.;]*\b(?:notice|notification|advertisement|listing|page|it) (?:itself )?(?:does|do) not\b[^\n.;]*|(?:listed )?as given in the notification|academic details[^\n.;]*"
    r"|[^\n.;]*\b(?:caste|experience|community|character) certificates?\b[^\n.;]*|[^\n.;]*\bliable to be (?:posted|transferred)\b[^\n.;]*"
    r"|(?m:^|(?<=[.;]\s))\W*no\b[^.;\n]*\b(?:is|are) (?:printed|given|mentioned|specified|listed|stated)\b[^.;\n]*"
    r"|for more details?[^\n]*|\bmore (?:eligibility )?details?\b[^\n]*"
    r"|(?m:^)[^\n]*\b(?:no objection certificate|N\.?O\.?C\.?)\b[^\n]*"
    r"|(?:(?<=[;\n])|(?<=\. )|(?m:^))\s*(?:the |and )?final[- ]year (?:students|candidates)\b[^\n.;]*"
    r"|(?:(?<=[;\n])|(?<=\. )|(?m:^))\s*(?:the )?(?:work )?experience (?:should|must|shall|will)(?: only)? be (?:from|counted|considered|supported|calculated|reckoned|certified)\b[^\n.;]*"
    r"|(?:(?<=[;\n])|(?<=\. )|(?m:^))\s*(?:the )?(?:recruitment|appointment|engagement|posting|joining) (?:will|shall|is|would) (?:be )?(?!only|open|limited|restricted|reserved)[^\n.;]*"
    r"|(?:(?<=[;\n])|(?<=\. )|(?m:^))[^\n.;]*\bfirst-time apprentice\w*[^\n.;]*"
    r"|(?m:^)\s*(?:time allowed|no ta/?da|vacanc\w+|post(?: name)?(?=\s*:)|reservation|relaxation|duration|tenure|period of|place of|note|remuneration|pay|salary|stipend|fellowship|selected candidates|selection|age relaxation|job profile|duties)\b[^\n]*"
    r"|(?:,? ?(?:as per|according to|in accordance with|as prescribed (?:by|in)|as defined (?:by|in)|in terms of|vide)) [^.;\n]*?(?:\bO\.? ?M\b|memorandum|guidelines?|norms|rules?|regulations?|dated|notification|orders?|standards?|govt|government|ugc|aicte|dst|icmr|csir)\b[^;\n]*?(?=[;\n]|\.\s|$)")
POSTWISE = re.compile(r"(?i)\b(?:post|subject|department|trade|discipline|unit)[- ]?wise\b")
OPTIONAL = re.compile(r"(?i)\b(?:prefer(?:red|ence|ential)|desirable|desired|added advantage|an advantage|will be an asset|weightage|given priority|additional qualification)\b")
_HARD = re.compile(r"(?i)degree|graduat|diploma|\bpass|\b1[02] ?-?th\b|b\.? ?tech|\bb\.? ?e\b|\bbca\b|b\.? ?sc|matric|intermediate|\d+ ?\+? ?(?:years?|yrs?)|licen[cs]e|certificate|\bITI\b")
CATEGORY = r"(?:SC|ST|PH|P\.?w\.?B?D|PwBDs?|PWD|OBC|BC|EBC|EWS|SEBC|MOBC|reserved(?: categor\w+)?)"
GENERAL_PERCENT = re.compile(rf"(?i)\b(?:for )?(?:general|gen|ur|unreserved)\b(?:\s*(?:/|,|&|and)\s*{CATEGORY})*(?: candidates?| categor\w+)?\s*[:\-–]?\s*(?:min\w*\s*)?(\d{{2}}(?:\.\d+)?)\s*%")
RELAXED_MARKS = re.compile(rf"(?i)[(\[]\s*\d+(?:\.\d+)?\s*%[^()\[\]]{{0,40}}\b(?:for|in case of|in respect of)\b[^()\[\]]*\b{CATEGORY}\b[^()\[\]]*[)\]]")
RELAXATION = re.compile(rf"(?i)[\(\[,;:]?\s*(?:and |relaxable (?:to|up ?to) \d+ ?%? (?:marks )?)?(?:for |in case of |to )?(?:the )?\b{CATEGORY}\b(?:\s*(?:/|,|&|and|or)\s*(?:{CATEGORY}|female|women|divyang\w*))*[^.\n;()%]{{0,60}}?\d+(?:\.\d+)?\s*%(?:\s*(?:marks?|relaxation))*(?: only)?(?: in aggregate)?\s*[\)\]]?")
AGE_TEXT = re.compile(r"(?i)\(?\b(?:(?:max(?:imum)?|min(?:imum)?|upper)\.? )?age(?: limit)?\b(?:\s*(?:between|is|as on[^:\n]{0,20}))?\s*[:\-–]?\s*[^\n;)]{0,70}?\d{1,2}[^\n;)]*\)?")
NUMBER_WORDS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), 1)}
NUMBER = r"\d+(?:\.\d+)?|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
# "of", "and" or a word may stand between the years and "experience", but not another qualification.
_WORD = r"(?:(?!(?:degree|graduat\w*|diploma|bachelor\S*|master\S*|plus|or)\b)[\w&/()'’,.-]+\s+)"
EXPERIENCE = re.compile(
    r"(?i)(?:(?:with|having|and|plus|\+|minimum|min\.?|at ?least|must have|post[- ]qualification)\s+)*"
    r"(?P<a>" + NUMBER + r")\s*(?:\([\w+ ]{1,12}\)\s*)?(?:\+|plus)?\s*(?:(?:-|–|to)\s*(?P<b>\d+)\s*)?-?(?P<unit>years?|yrs?|months?)['’]?\s*(?:\+\s*)?(?:ka\s+)?(?:of\s+)?"
    r"(?:" + _WORD + r"{0,9}?)(?:experiences?|exp\b\.?|practice(?: at (?:the )?bar)?|service\b)(?:\s+(?:in|as|at|of|with)\s+[^.;\n]*)?"
    r"|(?i:(?:minimum |total |relevant |work(?:ing)? |post[- ]qualification )*experience\s*(?:required|needed|essential|(?:in|of|with|on) [^.;:\n]{1,70}(?=:))?\s*(?:of|:|-|–|is)?\s*(?:at ?least |minimum |of )*)(?P<c>\d+(?:\.\d+)?)\s*(?:\+)?\s*(?:(?:-|–|to)\s*\d+\s*)?(?P<unit2>years?|months?)[^.;\n]*")
EXPERIENCE_VAGUE = re.compile(r"(?i)(?:relevant |work |working |practical |must be |sufficient |proven )*experience\b[^.;\n]*(?:requ\w*|mandatory|essential|necessary|must)[^.;\n]*|\b(?:must|should) (?:be|have)[a-z ]*experienced?\b[^.;\n]*|(?:practical |prior |relevant |work(?:ing)? )+experience\b[^.;\n]*|\bexperience\b\s*(?:in|of|with|as)\b[^.;\n]*")
YEARS_AT_WORK = re.compile(r"(?i)(?<!degree of )(?<!diploma of )(?<!qualification of )(?<!course of )(?<!programme of )(?<!program of )(?<!certificate of )(?<!duration of )(?<!duration )\b(?:(?:at ?least|minimum|min\.?|over|more than|about|approximately)\s+)+(?P<a>" + NUMBER + r")\s*(?:\([\w+ ]{1,12}\)\s*)?\+?\s*(?P<unit>years?|yrs?|months?)['’]?\s+(?:in|as|of (?:working|work|service|teaching|handling|doing|standing|active|continuous))\b[^.;\n]*(?P<c>(?!x)x)?(?P<unit2>(?!x)x)?")
NO_EXPERIENCE = re.compile(r"(?i)experience\s*[:\-–]?\s*(?:is )?(?:not (?:required|mandatory|necessary|applicable)|nil|na\b|n/a|none|no\b)[^.;\n]*|no (?:prior |previous |work )*experience[^.;\n]*|freshers? (?:can|may|are)[^.;\n]*|for freshers\s*:?")
FRESH_ONLY = re.compile(r"(?i)[^.;\n]*\b(?:(?:one|1)(?: \(\d+\))? year or more|more than (?:one|1) year)\b[^.;\n]*\b(?:not (?:be )?eligible|ineligible|(?:cannot|can not|need not) apply)\b[^.;\n]*|(?:have |having |with )?\bless than (?:one|1) year of [\w -]{0,30}experience\b[^.;\n]*")
PERCENT = re.compile(r"(?i)\b(?:with |a |an |at ?least |minimum |not less than |of |securing |aggregate |overall )*\(?(\d{2}(?:\.\d+)?)\s*(?:%|per ?cent(?:age)?)(?:\s*(?:of |or (?:above|more|higher)|and above|aggregate|marks?|in aggregate|score|overall|equivalent))*\)?")
CGPA = re.compile(r"(?i)\(?\b(?:with |a |an |at ?least |minimum |min\.? |not less than |of |having )*(?:C\.?G\.?P\.?A\.?|C\.?P\.?I\.?|S\.?G\.?P\.?A\.?)\s*(?:of|:|=|>=?|≥|is|at ?least|minimum|not less than|or above|\s)*\s*(\d(?:\.\d+)?)(?:\s*(?:/|out of|on|in)?\s*(?:a )?(?:scale of |point scale of )?\(?(?:out of )?10(?:\.0+)?\)?(?:[- ]point scale)?)?(?:\s*(?:or|and) (?:above|more|higher))?\)?"
                  r"|\b(\d(?:\.\d+)?)\s*(?:/|out of|on)?\s*(?:10(?:\.0+)?)?\s*(?:C\.?G\.?P\.?A\.?|C\.?P\.?I\.?)")
CLASS_MARK = re.compile(r"(?i)\b(?:in )?(first|1st|second|2nd|pass)[- ](?:class|division|div)\b(?: degree)?(?: from)?")
NOT_GRADUATE = re.compile(r"(?i)\(?(?:but )?(?:below|under) graduat\w+\)?|(?:should |must )?not (?:be )?(?:a )?graduat\w+|(?:should|must) not (?:have |possess )[^.;\n]*(?:graduat\w+|higher)[^.;\n]*|graduates? (?:are|is) not eligible")
FEMALE = re.compile(r"(?i)only (?:for )?(?:the )?(?:females?|women|ladies)\b(?: candidates?)?|\b(?:females?|women)(?: candidates?)? only|^\s*female candidates?\b|\((?:female|women|w)\)|\bfor (?:female|women)\b(?! ?:)")
MALE = re.compile(r"(?i)only (?:for )?(?:the )?(?:males?|men)\b(?: candidates?)?|\b(?:males?|men)(?: candidates?)? only|\((?:male|men|m)\)")
BOTH = re.compile(r"(?i)\bmale\b ?(?:/|&|and|or) ?\bfemale\b[^.;\n]*")
RELATED = re.compile(r"(?i)\b(?:in |with |the |of )*(?:related|relevant|respective|concerned|appropriate|corresponding|prescribed|specified|requisite|allied)\s*(?:the )?(?:trade|branch(?:e(?=s))?|subject|disciplines?|post|stream|field|area|speciali[sz]ation|engineering|qualification|domain|science)?s?(?:\s*(?:/|or|&|and)\s*(?:trade|branch|subject|discipline|stream|post|post wise|trade wise|field)s?)*\b|\bas per (?:the )?(?:trade|post)\b")
GENERAL_STREAM = re.compile(r"(?i)\b(?:in |of |with |from )*(?:any |the )?(?:general|non[- ]?engineering|non[- ]?technical) (?:streams?|disciplines?|graduat\w+)\b")
ANY = re.compile(r"(?i)\b(?:in |of |with |from )*(?:any|all)\s+(?:streams?|disciplines?|subjects?|branch(?:es)?|fields?|trades?|faculty|degree|speciali[sz]ation)(?:\s*(?:/|or|,)\s*(?:any )?(?:streams?|disciplines?|subjects?|branch(?:es)?))*\b|\bany graduate\b")
HARMLESS = set("""a an and any all of the in on for from to by with at or as is are be been being its it their his her other others under within per
 university universities institute institutes institution institutions board boards council college colleges school state central government govt india indian country
 recognised recognized recognise recognize recognition approved affiliated established incorporated accredited deemed statutory act law ugc aicte aiu nba naac foreign reputed
 pass passed passing exam exams examination examinations certificate certificates course courses degree degrees qualification qualifications qualified education educational
 equivalent equivalence equal similar same regular full time mode part-time marks mark minimum min least atleast aggregate overall class division grade score scored obtained securing
 candidate candidates applicant applicants person must should shall have has having hold holds holding possess possessing possesses complete completed successfully
 stream streams discipline disciplines subject subjects branch branches field trade level system standard form duration year years semester semesters four three two one 3 4 5 2 1
 eligible eligibility essential required requirement require mandatory compulsory necessary also will only above higher more than less not below up upto good sound basic working knowledge
 minimum maximum citizen citizens indians nationals residing applied applying apply position positions fresher freshers proof original copies documents requires require requiring needs need needed must-have
 able ability converse communicate communication skills skill test tests oral verbal written spoken reading writing speaking sc st obc ews ur pwd pwbd ph ncl oc bc mbc benchmark disability disabilities unreserved reserved
 allied sciences natural basic physical listed notified table see list point average cgpa cpi sgpa gpa scale throughout consistently career academic record records brilliant excellent
 proficiency proficient approximately approx private operations operation around about either following accepted integrated std skilled aged most can documentation procedures software tools basics fluent language languages able-bodied
 nationally internationally preferably candidate's allowed minutes package specified including etc
 engineer engineering technical technological technology professional etc etc. viz. namely i.e. e.g. pursued studied study studying completed completion awarded obtained conferred issued valid
 joining date time years' year's long short appearing appeared final results result awaited interview selection appointment appointed engagement engaged hiring recruitment advertisement notice notification
) ( - – — : ; , . / & + ' " ‘ ’ “ ” [ ] | * · • such that who which i.e ie e.g eg viz following any one main major minor relevant related including include includes
 10 12 th nationality national citizen general category male female both
 english medium recognised/recognized faculty post posts integrated dual 4-year 3-year 5-year 2-year yearly physically mentally fit sound mind healthy well disciplined""".split())


_AND_ANOTHER = re.compile(r"(?i)\s(?:and|&)\s(?=(?:(?:a|an|the|good|working|prior|relevant|proven|basic|sound|some|additional|valid)\s)*(?:knowledge|experience|skills?|ability|certific\w*|proficien\w*|familiar\w*|exposure|candidates|those|diploma|degree|graduat\w*|master\w*|higher|post|p\.?g|ph\.?d|m\.|b\.|licen\w*|typing|computer|gate|net)\b)")


def required_part(text):
    """The text without what is only preferred: "3 years experience, preferably in a bank" -> "3 years experience"."""
    text = re.sub(r"(?i)\([^()]*\b(?:prefer\w*|desirabl\w*)[^()]*\)", " ", text)
    text = re.sub(r"(?i)^(\W*)preferabl[ey]\b", r"\1", text)  # a whole requirement that starts with it still says who they want
    text = re.sub(r"(?i),?\s*\bpreferabl[ey]\b[^.;,\n]*", " ", text)
    text = re.sub(r"(?i)\bdesirable\s*(?:qualifications?|experience|skills?)?\s*[:–-][^\n]*", " ", text)
    out = []
    for sentence in re.split(r"(\.\s+(?=[A-Z])|[;\n])", text):
        m = OPTIONAL.search(sentence)
        if m:
            comma = max(sentence.rfind(",", 0, m.start()), *(a.start() for a in _AND_ANOTHER.finditer(sentence, 0, m.start())), -1)
            sentence = sentence[:comma] if comma > 0 and _HARD.search(sentence[:comma]) and not re.match(r"(?i)\W*(?:candidates?|preference|priority|those|persons?)\b", sentence) else " "
        out.append(sentence)
    return "".join(out)


# "Post graduate degree. For Engineering / IT / CS: first class graduate degree of four years": two ways in, whatever stands between them.
_ENGINEERS = r"for engineering(?:\s*(?:/|,|&|and|or)\s*(?:IT\b|CS\b|computer science|information technology|technology))+"
_ENGINEERS_TOO = re.compile(r"(?i)(?:\n|[.;]\s|^)\W*(?:\(?\d{1,2}[.)]\s*)?(?=" + _ENGINEERS + ")")


def _tidy(text):
    text = (text or "").replace("\u2019", "'").replace("\u2018", "'").replace("`", "'").replace("\u201c", '"').replace("\u201d", '"')
    engineers = _ENGINEERS_TOO.search(text)
    if engineers and text[:engineers.start()].strip():
        others = re.sub(r"(?m)^\s*\(?\d{1,2}[.)]\s+", "", text[:engineers.start()].strip())
        others = re.sub(r"(?i)(?:\s*\n\s*|[.;]\s+)(?:\(?\d{1,2}[.)]\s*)?(?=(?:first|second|1st|2nd|post)\b)", " OR ", others)
        text = others.rstrip(" .;,") + " OR " + text[engineers.end():]
    text = re.sub(r"\bform (?=any|a recogni)", "from ", text)
    text = re.sub(r"(?i)\bB\. ?E\.? ?/ ?B\. ?Tech\b", "B.E/B.Tech", text)
    text = re.sub(r"(?i)\b(engineering|engg\.?)(?:\s*,\s*|\s+or\s+|\s*/\s*)technology\s+or\s+medicine\b", r"\1/Technology OR MBBS", text)
    text = re.sub(r"(?i)\b(engineering|engg\.?)\s+(?:or|and|&)\s+technology\b", r"\1/Technology", text)
    text = re.sub(r"(?i)\b(?:graduat\w+|bachelor'?s?(?: degree)?|degree)\s+(?:in|from|of)\s+any\s+(?:branch|discipline|stream|field)\s+(?:of|in)\s+(?:engineering|engg\.?|technology)\b(?:\s*/\s*technology)?", "B.E/B.Tech in any branch", text)
    text = re.sub(r"(?im)\b(or)\s*\(?(?:\d{1,2}|[a-d]|i{1,3}|iv)[.)]\s+(?=\w)|^\s*\(?(?:\d{1,2}|[a-d]|i{1,3}|iv)[.)]\s+(?=[A-Z])", lambda m: "OR " if m.group(1) else "", text)  # "1. ... Or 2. ..."
    text = re.sub(r"(?i)\b(?:established|incorporated|constituted)(?: or incorporated)? (?:by|under) (?:an? )?(?:the )?(?:act|law|statute)s?(?: of [a-z ]*(?:parliament|legislature))?\b", " ", text)
    text = re.sub(r"(?i)\bor\s+(?:any other |an? |its |any )?equivalent(?: (?:degree|qualification|diploma|exam\w*|grade|certificate|course|cgpa))*\b", " ", text)
    text = re.sub(r"(?i)\bno\.? ?(?=[\w/().-]*\d)[A-Z][\w/().-]*(?:,? ?dated:? ?[\d./-]+)?", " ", text)
    text = re.sub(r"\b(?:OR|or|Or)(?:\s*[,;:]?\s*\b(?:OR|or|Or)\b)*\s*[,:]\s*", "OR ", text)
    text = re.sub(r"(?i)(?:\b" + _ENGINEERS + r"|\bfor engineering\b)(?: candidates| graduates)?\s*(?:\([^)]*\))?\s*[:,–-]*\s*(?:(?:first class|four|4|an?|years?|yrs?)[\s-]*)*(?:(?:graduate|bachelor'?s?|engineering)\s*)*degree(?: of (?:four|4) years)?",
                  lambda m: "B.E/B.Tech in any branch" + (" with first class" if "first class" in m.group().lower() else ""), text)
    text = re.sub(r"(?i)\b(?:in|at) (?:the )?qualifying (?:degree|exam\w*)(?: level)?\b", " ", text)
    text = re.sub(r"(?im)^(\W*or\s+)?(?:option|alternative|route|pathway)\s*\d\s*[:.)–-]+\s*", r"\1", text)
    text = BOILERPLATE.sub("", text)
    text = GENERAL_PERCENT.sub(r" \1% ", text)
    text = RELAXED_MARKS.sub(" ", text)
    text = RELAXATION.sub(" ", text)
    return re.sub(r"[ \t]+", " ", required_part(text))


def _clauses(text):
    """Lines, joined where one ends or the next begins with OR, then split where a new sentence starts."""
    joined = []
    for line in (part.strip(" ;,") for part in text.split("\n")):
        if not re.search(r"\w", line):
            continue
        starts_or = re.match(r"(?i)(?:or|/)\b", line)
        if joined and (starts_or or re.search(r"(?:\bOR|\bor|/)\s*$", joined[-1])):
            joined[-1] += " \x02 " + line
        else:
            joined.append(line)
    for line in joined:
        start = 0
        for m in re.finditer(r"[.;]\s+(?=[A-Z0-9(])", line):
            before = line[start:m.start()]
            if line[m.start()] == "." and re.search(r"(?:^|[\s(/.])(?:[A-Z]|Ph|Sc|Tech|Com|Engg?|Elec|Mech|Comp|Agri|Ag|Agril|Stat|Bio|Vet|Dept|Univ|Inst|Hons|No|Govt|Rs|Dr|Ed|Lib|Pharm|etc|viz|Std|Sr|Jr|min|Min|i\.e|e\.g)$", before):
                continue
            if re.match(r"(?i)or\b", line[m.end():]):
                continue
            yield before
            start = m.end()
        yield line[start:]


# ----------------------------------------------------------------------------- reading one alternative

_AND = re.compile(r"(?i)\b(?:with|and|along|plus|having|also|must|should|having|possess\w*|followed by|after)\b|[&+;.\n]")


def _years(m):
    if re.search(r"(?i)\b(?:up ?to|less than|below|maximum|not more than)\s*(?:the )?$", m.string[max(0, m.start() - 20):m.start("a") if m.group("a") else m.start("c")]):
        return 0
    value = m.group("a") or m.group("c")
    years = NUMBER_WORDS.get(value.lower()) if value.lower() in NUMBER_WORDS else float(value)
    if (m.group("unit") or m.group("unit2") or "").lower().startswith("m"):
        years = round(years / 12, 2)
    return int(years) if years == int(years) else years


def _scan(patterns, text):
    """All matches of the listed patterns, earliest first; at one position the first pattern listed wins."""
    compiled = _COMPILED.setdefault(id(patterns), [(re.compile(r"(?<![A-Za-z])(?:" + p + ")"), made) for p, made in patterns])
    found, at, ahead = [], 0, [regex.search(text) for regex, _ in compiled]
    while True:
        best = None
        for i, (regex, made) in enumerate(compiled):
            m = ahead[i]
            if m and m.start() < at:
                m = ahead[i] = regex.search(text, at)
            if m and m.end() > m.start() and (best is None or m.start() < best[0].start()):
                best = (m, made)
        if not best:
            return found
        found.append(best)
        at = best[0].end()


_COMPILED = {}
_PLAIN_SUBJECT = re.sub(r"\?P<s\d+>", "?:", _SUBJECT.pattern)
_SUBJECT_JUST_BEFORE = re.compile("(?:" + _PLAIN_SUBJECT + r")(?:[ /&]+(?i:engineering|engg\.?|technology|science))*\s*$")


def _ends_with_qualification(text):
    found = _scan(QUALIFICATIONS, text)
    return bool(found) and not re.search(r"\w", text[found[-1][0].end():])


def _blank(text, start, end):
    return text[:start] + "\x00" * (end - start) + text[end:]


def _alternative(text, post_subjects):
    """One alternative -> lists of conditions (several when it is a slash list like "MBA / B.Tech")."""
    conditions, original = [], text

    def take(regex, make):
        nonlocal text
        for m in list(regex.finditer(text)):
            made = make(m)
            if made is not None:
                conditions.append(made)
            text = _blank(text, m.start(), m.end())

    take(FRESH_ONLY, lambda m: _q("fresher"))
    take(NO_EXPERIENCE, lambda m: None)
    take(EXPERIENCE, lambda m: _q("experience", years=_years(m)))
    take(YEARS_AT_WORK, lambda m: _q("experience", years=_years(m)))
    take(EXPERIENCE_VAGUE, lambda m: _q("experience", years=None))
    take(NOT_GRADUATE, lambda m: _q("not-graduate"))
    take(BOTH, lambda m: None)
    take(FEMALE, lambda m: _q("gender", name="female"))
    take(MALE, lambda m: _q("gender", name="male"))
    if not re.search(r"(?i)degree|graduat|\bB\.? ?A\b|bachelor|master", text):
        for m in list(re.finditer(rf"(?i)\b(?:studied|with|and|in|of|pass(?:ed)?)\s+(?:in )?(?:the )?({LANGUAGES})\b(?: language| medium| subject)?", text)):
            conditions.append(_q("language", name=m.group(1).lower()))
            text = _blank(text, m.start(), m.end())
    for patterns in (EXTRAS, KNOWLEDGE):
        for m, made in _scan(patterns, text):
            if made == "language":
                conditions.extend(_q("language", name=x.lower()) for x in re.findall(rf"(?i)\b(?:{LANGUAGES})\b", m.group()))
            else:
                conditions.append(dict(made))
            text = _blank(text, m.start(), m.end())
    percents = [float(m.group(1)) for m in PERCENT.finditer(text) if 30 <= float(m.group(1)) <= 95]
    grades = [float(m.group(1) or m.group(2)) for m in CGPA.finditer(text) if 4 <= float(m.group(1) or m.group(2)) <= 9.5]
    text = CGPA.sub(lambda m: "\x00" * len(m.group()), text)
    text = PERCENT.sub(lambda m: "\x00" * len(m.group()), text)
    for m in CLASS_MARK.finditer(text):
        percents.append({"f": 60.0, "1": 60.0, "s": 45.0, "2": 45.0}.get(m.group(1)[0].lower(), 33.0))
    text = CLASS_MARK.sub(lambda m: "\x00" * len(m.group()), text)
    percent = max(percents) if percents else None

    # Qualifications in groups: "/" , "," and "or" join a group, "with" and "and" start the next one.
    # A group after a "/" of its own is another way in: "B.Sc in Agriculture / B.Tech in Computer Science".
    groups, instead, end = [], [], 0
    for m, made in _scan(QUALIFICATIONS, text):
        between = text[end:m.start()]
        if groups and re.fullmatch(r"(?i)degrees?(?: holders?)?", m.group()) and re.fullmatch(r"[\s.()\x00]*", between):
            groups[-1][-1][2] = end = m.end()  # the word "degree" in "Ph.D Degree" or "MBA Degree"
            continue
        same = groups and not _AND.search(re.sub(r"\x00+", " ", between)) and not _SUBJECT.search(between.split("/")[0] if "/" in between else "")
        entry = [dict(made), m.start(), m.end()]
        if same or (groups and re.fullmatch(r"[\s/,()\x00]*(?:&|and)?[\s/,()]*", between) and groups[-1][-1][0]["need"] == made["need"] == "degree"):
            groups[-1].append(entry)
        else:
            instead.append(bool(groups) and "/" in between and not _AND.search(re.sub(r"\x00+", " ", between).replace(".", " ")))
            groups.append([entry])
        end = m.end()

    leftovers, terms, last_named = [], [], []
    if groups:
        leftovers.append(re.sub(r"^[\s\x00]*(?:" + _PLAIN_SUBJECT + r")\s*/", " ", text[:groups[0][0][1]]))  # "... or Agricultural Science / B.Tech"
    else:
        leftovers.append(text)
    for i, group in enumerate(groups):
        stop = groups[i + 1][0][1] if i + 1 < len(groups) else len(text)
        tail = text[group[0][2]:stop]
        for entry in group[1:]:  # words between the members of the group
            tail = tail.replace(text[entry[1]:entry[2]], " ", 1)
        general_stream = GENERAL_STREAM.search(tail)
        tail = GENERAL_STREAM.sub(" ", tail)
        any_subject = ANY.search(tail)
        tail = ANY.sub(" ", tail)
        related = RELATED.search(tail) or re.search(r"(?i)\b(?:relevant|related|appropriate|concerned)\b", text[max(0, group[0][1] - 12):group[0][1]] + text[group[0][1]:group[0][2]])
        tail = RELATED.sub(" ", tail)
        before = _SUBJECT_JUST_BEFORE.search(text[:group[0][1]].replace("\x00", " "))  # "Civil Engineering Degree"
        named = subjects_in(tail) or (subjects_in(before.group()) if before else [])
        if before:
            leftovers[-1] = leftovers[-1].replace("\x00", " ").rstrip()[: -len(before.group().rstrip())]
        last_named = [] if any_subject else named
        generic_engineering = re.search(r"(?i)\b(?:engineering|engg|technology)\b", tail)
        engineering_itself = re.search(r"(?i)\b(?:engineering|engg|technology)\b", re.sub(r"(?i)\x01[\s/&]*(?:engineering|engg\.?|technology)", " ", _SUBJECT.sub("\x01", tail)))
        leftovers.append(re.sub(r"(?i)\b(?:engineering|engg|technology|technological)\b\.?", " ", _SUBJECT.sub(" ", tail)))
        members = [entry[0] for entry in group]
        specific = [q for q in members if q["need"] == "degree" and q["kind"]]
        if specific:  # "Bachelor Degree B.B.A., B.Com" names the degrees: the general words add nothing
            generic = [q for q in members if q["need"] == "degree" and not q["kind"]]
            if generic and not (any_subject and not members[0]["kind"]):
                members = [q for q in members if q not in generic]
        made = []
        for q in members:
            q = dict(q)
            if q["need"] == "degree":
                if q["kind"] in ("", "btech", "bsc"):
                    subjects = list(q["in"]) if q["kind"] == "bsc" else []
                    if general_stream:
                        subjects = ["general"]
                    elif any_subject:
                        subjects = ["any" if q["kind"] == "" else "engineering" if q["kind"] == "btech" else "science"]
                    elif named:
                        subjects = named
                        if generic_engineering and q["kind"] == "" and set(named) <= ENGINEERING:
                            q["kind"] = "btech"
                        elif engineering_itself and q["kind"] == "":
                            subjects = [*named, "engineering"]
                    elif related:
                        subjects = post_subjects or ["related"]
                    elif q["kind"] == "btech" or (generic_engineering and q["kind"] == ""):
                        q["kind"] = "btech"
                        subjects = [s for s in post_subjects if s in ENGINEERING] or ["engineering"]
                        q["open"] = not general_stream
                    elif not subjects:
                        subjects = ["any"]
                        q["open"] = True  # no subject given here: one named further on may be meant
                    q["in"] = subjects
                if percent:
                    q["percent"] = percent
                elif grades:
                    q["cgpa"] = max(grades)
            elif q["need"] in ("class12", "class10"):
                school = [s for s in named if s in ("science", "maths", "physics", "chemistry", "biology", "commerce", "arts", "agriculture", "language", "computer")]
                if school and not any_subject:
                    q["with"] = school
                others = [s for s in named if s not in school]
                if others and i == len(groups) - 1 and len(groups) == 1:
                    leftovers.append(" ".join(others))
                if percent:
                    q["percent"] = percent
            if q not in made:
                made.append(q)
        if instead[i]:
            terms[-1] += made
        else:
            terms.append(made)
    results = [[]]
    for made in terms:
        results = [r + [q] for r in results for q in made][:24]

    odd = " ".join(leftovers).replace("\x00", " ")
    odd = _SUBJECT.sub(lambda m: m.group() if not groups else " ", ANY.sub(" ", RELATED.sub(" ", odd))) if not groups else odd
    words = re.findall(r"[A-Za-z][A-Za-z.'/-]*[A-Za-z]|[A-Za-z]", odd)
    unknown = [w for w in words if w.lower().strip(".'") not in HARMLESS and not all(p in HARMLESS or not p for p in re.split(r"[./'-]", w.lower()))]
    if unknown:
        conditions.append(_q("unclear", text=short(re.sub(r"\s+", " ", original).strip(" .;:,-"), 200), words=" ".join(unknown)[:120]))
    return [r + conditions for r in results], last_named, percent


_LEVELS = [r"(?i)\b10 ?-?th\b|matric|sslc", r"(?i)\b12 ?-?th\b|intermediate|10 ?\+ ?2|\bhsc\b|puc\b", r"(?i)diploma|\bITI\b|\bGNM\b|\bANM\b", r"(?i)degree|graduat|bachelor|b\.? ?tech|b\.? ?sc\b", r"(?i)master|post ?graduat|m\.? ?sc\b|m\.? ?tech|ph\.? ?d"]


def is_summary(text):
    """True for a list that covers many posts at once and says nothing exact about any of them."""
    line = text.strip()
    if re.search(r"(?i)\bfrom\b.{3,60}\bto\b.{3,60}(?:depending|by post|as per post|according)|\b(?:varies|depending on|differs?|according to) (?:by |with |on |to )?(?:the )?post|post-specific|see (?:the )?(?:[\w-]+ ){0,3}(?:table|list|below)", line):
        return True
    return "\n" not in line and line.count(",") >= 2 and sum(bool(re.search(p, line)) for p in _LEVELS) >= 3 and not re.search(r"(?i)\bor\b.*\bor\b|\byears?\b", line)


def read_needs(text, post=""):
    """The conditions in a posting's eligibility text, as clauses of alternatives (see the top of this file)."""
    post_subjects = subjects_in(post)
    clauses = []
    for clause in _clauses(_tidy(text)):
        if PHYSICAL.search(clause) and not re.search(r"(?i)degree|graduat|intermediate|10 ?\+ ?2|matric|diploma", clause):
            clauses.append([[_q("physical", text=short(re.sub(r"\s+", " ", clause).strip(" .;:-"), 160))]])
            continue
        clause = AGE_TEXT.sub(" ", clause)
        if not re.search(r"[A-Za-z0-9]", clause):
            continue
        # Split at OR; a piece without a qualification of its own ("... Electrical or Electronics") belongs to the one before.
        pieces = []
        for piece in re.split(r"\s+(?:OR|or|Or)\s+(?!equivalent|higher|above|more|its|any other equivalent)|^(?:OR|or)\s+|\s+(?:OR|or)$", clause):
            if not piece or not re.search(r"[A-Za-z]{2}|\d\s*%", piece):
                continue
            if pieces and not _scan(QUALIFICATIONS, piece) and not re.search(r"(?i)\b(?:CCC|licen[cs]e|GATE)\b|\b[OA]['\" ]{0,3}level\b", piece):
                pieces[-1] += " / " + piece
            else:
                pieces.append(piece)
        alternatives, percents, subjects = [], [], []
        for piece in pieces:
            lists, named, percent = _alternative(piece.replace("\x02", " "), post_subjects)
            alternatives.append(lists)
            percents.append(percent)
            subjects.append(named)
        apart = [bool(re.search(r"(?:\x02|[;\n])\s*$", a) or re.match(r"\s*\x02", b)) for a, b in zip(pieces, pieces[1:])] + [True]
        for i in range(len(alternatives) - 2, -1, -1):  # "Bachelor's or Master's Degree in Electronics": the subject counts for both
            if not subjects[i] and not apart[i] and _ends_with_qualification(pieces[i]):
                subjects[i] = subjects[i + 1]
                for c in (c for conditions in alternatives[i] for c in conditions if c.get("open")):
                    wanted = [s for s in subjects[i] if c["kind"] == "" or s in ENGINEERING]
                    c["in"] = wanted or c["in"]
        for c in (c for lists in alternatives for conditions in lists for c in conditions):
            c.pop("open", None)
        for i, lists in enumerate(alternatives):  # "B.Tech or MCA with 60%": the marks count for both
            later = next((p for p in percents[i:] if p), None)
            if percents[i] is None and later:
                for conditions in lists:
                    for c in conditions:
                        if c["need"] in ("degree", "class12", "class10"):
                            c["percent"] = later
        # "B.Tech or MCA, with 3 years' experience": the experience counts for both, unless each has its own or they are separate lines.
        worked = [[c for conditions in lists for c in conditions if c["need"] == "experience"] for lists in alternatives]
        for i in range(len(alternatives) - 2, -1, -1):
            if not worked[i] and worked[i + 1] and not apart[i]:
                worked[i] = worked[i + 1]
                for conditions in alternatives[i]:
                    conditions.append(dict(worked[i][0]))
        if len(alternatives) == 1 and percents[0] and not _scan(QUALIFICATIONS, clause):  # "Minimum 60% Marks." on its own line
            for c in (c for cl in clauses for conditions in cl for c in conditions):
                if c["need"] in ("degree", "class12", "class10"):
                    c["percent"] = max(percents[0], c.get("percent") or 0)
        flat = [conditions for lists in alternatives for conditions in lists if conditions]
        if flat and len(flat) == sum(len(lists) for lists in alternatives):
            clauses.append(flat)
    return clauses


def read_experience(line):
    """Years asked for in a line that is known to be about experience: a number, None when it gives none, or -1 for no experience."""
    text = required_part(line)
    if NO_EXPERIENCE.search(text) or re.search(r"(?i)\bnil\b|not (?:required|specified|mandatory|necessary|applicable|asked|printed|mentioned)|\bfresher|^\W*(?:na|no|none)\W*$|no (?:minimum )?experience", text):
        return -1
    if not re.search(r"[A-Za-z0-9]", text):
        return -1
    # "Desirable: 1 year. The tenure is six months": the months are not experience.
    sentences = [s for s in re.split(r"(?<=[a-z0-9)])\.\s+", text) if re.search(r"(?i)experience", s) or not re.search(r"(?i)\b(?:tenure|fixed period|duration|initially|extend\w*|contract period|probation|age)\b", s)]
    if OPTIONAL.search(line) and len(re.split(r"(?<=[a-z0-9)])\.\s+", line)) > 1:  # what follows a wish for experience is about something else
        sentences = [s for s in sentences if re.search(r"(?i)experien|\b(?:years?|yrs?|months?|work\w*|served|service)\b", s)]
        if not sentences:
            return -1
    text = " ".join(sentences)
    found = []
    for number, unit in re.findall(r"(?i)\b(" + NUMBER + r")\s*(?:\([\w+ ]{1,12}\)\s*)?(?:\+|plus)?\s*(?:(?:-|–|to)\s*\d+\s*)?[- ]?(years?|yrs?|months?)", text):
        years = NUMBER_WORDS.get(number.lower()) or float(number)
        found.append(round(years / 12, 2) if unit.lower().startswith("m") else years)
    return (lambda y: int(y) if y == int(y) else y)(min(found)) if found else None
