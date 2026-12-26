"""Reading whole pages and putting both sites together, without the internet. Run with: python3 -m unittest discover -s collector"""
import json
import os
import tempfile
import unittest
from datetime import date, timedelta

import govt
from test_eligibility import brief
from webpage import short

HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = date.today()


def day(n):
    return (TODAY + timedelta(days=n)).strftime("%d/%m/%Y")


def iso(n):
    return (TODAY + timedelta(days=n)).isoformat()


def table(*rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows) + "</table>"


def bullets(*lines):
    return "<ul>" + "".join(f"<li>{x}</li>" for x in lines) + "</ul>"


def sarkariresult(last=20):
    return f"""<h1>Bihar BPSC Education Officer Recruitment 2026 Apply Online for 935 Post</h1>
      {table(('Post Date / Update :', '01 December 2026 | 09:31 AM'))}
      <h2>Bihar Public Service Commission (BPSC)</h2><h2>BPSC Education Officer Recruitment 2026</h2><h2>Advt. No.-16/2026 : Short Details of Notification</h2>
      <h3>Important Dates</h3>{bullets(f'Application Begin : {day(-5)}', f'Pay Exam Fee Last Date : {day(last - 1)}', f'Last Date for Apply Online : {day(last)}', 'Exam Date : As per Schedule')}
      <h3>Application Fee</h3>{bullets('General / BC / EWS : 100/-', 'SC / ST / PH : 25/-')}
      <h2>Age Limit as on 01/08/2026</h2>{bullets('Minimum Age : 21 Years', 'Maximum Age : 37 Years for Male', 'Maximum Age : 40 Years for Female', 'Age Relaxation Extra as per Rules')}
      <h2>Vacancy Details Total : 935 Post</h2>
      {table(('Post Name', 'Total Post', 'Eligibility'), ('Education Officer', '935', bullets('Bachelor Degree in Any Stream from Any Recognized University in India.', 'More Eligibility Details Read the Notification.')))}
      <h2>Category Wise Vacancy Details</h2>
      {table(('Post Name', 'UR', 'EWS', 'BC', 'SC', 'Total'), ('Education Officer', '374', '93', '308', '160', '935'))}
      <h2>Interested Candidates Can Read the Full Notification Before Apply Online.</h2>
      {table(('Apply Online', '<a href="https://bpsconline.bihar.gov.in/">Click Here</a>'),
             ('Download Notification', '<a href="https://bpsc.bihar.gov.in/advt-16.pdf">Click Here</a>'),
             ('Official Website', '<a href="https://bpsc.bihar.gov.in/">BPSC Official Website</a>'),
             ('Join Telegram', '<a href="https://t.me/SarkariResult">Click Here</a>'))}"""


def freejobalert(last=12):
    return f"""<h1>IIT Patna Project Recruitment 2026 - 3 Project Assistant and Lab Attendant posts</h1>
      {table(('Particulars', 'Details'), ('Organisation', 'Indian Institute of Technology Patna'), ('Last Date to Apply', day(last)), ('Application Mode', 'Online'), ('Application Fee', 'No fee'), ('Job Location', 'Patna, Bihar'))}
      <h2>Vacancy Details</h2>
      {table(('Post Name', 'No. of Posts', 'Qualification', 'Age Limit'),
             ('Project Assistant', '2', 'B.Tech in Computer Science / IT with 60% marks', 'Up to 35 years'),
             ('Lab Attendant', '1', '10th pass with ITI Certificate', '18 to 25 years'))}
      <h2>Important Links</h2>
      {table(('Official Notification', '<a href="https://www.iitp.ac.in/advt.pdf">Click Here</a>'), ('Official Website', '<a href="https://www.iitp.ac.in">Click Here</a>'))}
      <h2>FAQ</h2><p>Retired persons only? No.</p>"""


SR_URL, FJA_URL = "https://www.sarkariresult.com/2026/bpsc-education-officer/", "https://www.freejobalert.com/articles/iit-patna-project-assistant-recruitment-2026-123456"
TWIN_URL = "https://www.freejobalert.com/articles/bpsc-education-officer-recruitment-2026-123457"
SR_ENTRY = {"id": 77, "link": SR_URL, "title": {"rendered": "BPSC Education Officer Online Form 2026 for 935 Post"}, "modified": "2026-12-01T09:30:43"}


def fja_index(last=12):
    row = lambda board, post, qual, url: table((day(-2), board, post, qual, "Advt 1", day(last), f'<a href="{url}">Get Details</a>'))
    return ("<h2>All India</h2>" + row("IIT Patna", "Project Assistant, Lab Attendant – 3 Posts", "10TH, B.Tech/B.E", FJA_URL)
            + row("BPSC", "Education Officer – 935 Posts", "Any Graduate", TWIN_URL)).replace("10TH", "10th")


TWIN = f"""<h1>BPSC Education Officer Recruitment 2026 - 935 posts</h1>
  {table(('Particulars', 'Details'), ('Organisation', 'Bihar Public Service Commission'), ('Post Name', 'Education Officer'), ('Vacancies', '935'), ('Qualification', 'Any Graduate'),
         ('Last Date to Apply', day(20)), ('Salary', 'Level 5'), ('Age Limit', '21 to 37 years'))}"""


class Site:
    """Stands in for both sites and counts what is asked of them."""
    def __init__(self, **down):
        self.asked, self.down = [], down

    def __call__(self, url):
        self.asked.append(url)
        if ("sarkariresult" in url and self.down.get("sr")) or ("freejobalert" in url and self.down.get("fja")):
            raise OSError("no answer")
        if "wp-json" in url:
            return json.dumps([SR_ENTRY])
        return {govt.FJA_INDEX: fja_index(), SR_URL: sarkariresult(), FJA_URL: freejobalert(), TWIN_URL: TWIN}[url]


class Pages(unittest.TestCase):
    def test_sarkariresult(self):
        job = govt.read_sarkariresult(sarkariresult(), SR_ENTRY)
        self.assertEqual((job["title"], job["org"], job["type"]), ("BPSC Education Officer", "Bihar Public Service Commission (BPSC)", "Regular"))
        self.assertEqual((job["opens"], job["closes"], job["fee"], job["mode"]), (iso(-5), iso(20), "₹100", "Online"))
        self.assertEqual(job["links"], {"apply": "https://bpsconline.bihar.gov.in/", "notification": "https://bpsc.bihar.gov.in/advt-16.pdf", "website": "https://bpsc.bihar.gov.in/"})
        (post,) = job["posts"]
        self.assertEqual((post["name"], post["total"], post["general"], post["ews"]), ("Education Officer", 935, 374, 93))
        self.assertEqual((post["age"]["min"], post["age"]["max"], post["age"]["on"]), ([21], [37], "2026-08-01"))
        self.assertEqual(brief(post["needs"]), "degree any kind in any")
        self.assertEqual(post["education"], "Bachelor Degree in Any Stream from Any Recognized University in India.")

    def test_freejobalert(self):
        row = {"section": "All India", "posted": day(-2), "board": "IIT Patna", "post": "Project Assistant, Lab Attendant – 3 Posts", "qual": "10th, B.Tech/B.E", "last": day(12), "url": FJA_URL}
        job = govt.read_freejobalert(freejobalert(), row)
        self.assertEqual((job["org"], job["type"], job["closes"], job["fee"], job["location"]), ("IIT Patna", "Contract", iso(12), "Free", "Patna, Bihar"))
        assistant, attendant = job["posts"]
        self.assertEqual((assistant["name"], assistant["total"], assistant["age"]["max"], brief(assistant["needs"])), ("Project Assistant", 2, [35], "degree btech in computer 60%"))
        self.assertEqual((attendant["name"], attendant["age"]["min"], attendant["age"]["max"]), ("Lab Attendant", [18], [25]))
        self.assertIn("an ITI certificate", brief(attendant["needs"]))
        self.assertEqual(job["closed_to"], "")  # the question about retired persons is not a condition

    def test_a_result_page_is_not_a_job(self):
        self.assertIsNone(govt.read_sarkariresult(sarkariresult(), {**SR_ENTRY, "title": {"rendered": "BPSC Education Officer Result 2026"}}))


class Limits(unittest.TestCase):
    def test_who_a_job_is_limited_to(self):
        for text, group in [
            ("Deputation basis: officers of the Central Government", "government employees on deputation"), ("Limited Departmental Competitive Examination", "people already in the service"),
            ("Special drive for SC/ST candidates only", "reserved categories"), ("Only for ex-servicemen", "ex-servicemen"), ("Recruitment of Constable under Sports Quota", "sports quota"),
            ("Retired officers of banks", "retired staff"), ("Assistant Recruitment 2026", ""), ("Preference will be given to retired officers", ""),
        ]:
            with self.subTest(text=text):
                self.assertEqual(govt.closed_to(text), group)

    def test_residents(self):
        self.assertTrue(govt.residents_only("Candidates must be domiciled in Bihar"))
        self.assertTrue(govt.residents_only("Must be native (mool niwasi) of Chhattisgarh State; preference to natives of Dantewada"))
        self.assertFalse(govt.residents_only("Open to all Indian citizens"))
        self.assertFalse(govt.residents_only("Reservation benefits only for residents of Bihar"))

    def test_posts_for_women_and_reserved_posts(self):
        self.assertEqual(brief(govt.post_record("Lady Warden")["needs"]), "female")
        self.assertEqual(brief(govt.post_record("Staff Nurse (Male)")["needs"]), "")
        self.assertEqual(brief(govt.post_record("Clerk (Backlog)")["needs"]), "reserved")


class Text(unittest.TestCase):
    def test_long_text_is_cut_between_words(self):
        self.assertEqual(short("Shivaji University, Kolhapur", 40), "Shivaji University, Kolhapur")
        self.assertEqual(short("Shivaji University, Kolhapur", 24), "Shivaji University…")

    def test_words_about_the_listing_site_are_left_out(self):
        self.assertEqual(govt.post_record("X", education="Any graduate. For Post Wise Eligibility Details Click Here.")["education"], "Any graduate.")


class Run(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = folder.name
        with open(os.path.join(HERE, "govt_config.json")) as f:
            config = {**json.load(f), "index_pages": 1}
        self.config = os.path.join(self.data, "config.json")
        with open(self.config, "w") as f:
            json.dump(config, f)
        self.addCleanup(setattr, govt, "log", govt.log)
        govt.log = lambda message: None

    def run_with(self, site):
        govt.run(self.config, self.data, get=site)
        with open(os.path.join(self.data, "govt.json")) as f:
            return json.load(f)

    def test_both_sites_together(self):
        site = Site()
        data = self.run_with(site)
        self.assertEqual([j["title"] for j in data["jobs"]], ["Project Assistant, Lab Attendant", "BPSC Education Officer"])  # by last date
        self.assertEqual(data["checked"], 2)  # the opening on both sites counts once
        bpsc = data["jobs"][1]
        self.assertEqual((bpsc["place"], bpsc["other"]["source"]["name"], bpsc["salary"]), ("Bihar", "FreeJobAlert", "Level 5"))
        self.assertEqual(len(site.asked), 5)

        again = Site()
        self.assertEqual(self.run_with(again)["jobs"], data["jobs"])
        self.assertEqual(len(again.asked), 2)  # only the two lists: no page has changed

    def test_one_site_down_keeps_what_was_known(self):
        before = self.run_with(Site())
        after = self.run_with(Site(sr=True))
        self.assertEqual([s["ok"] for s in after["sources"]], [False, True])
        self.assertEqual(after["jobs"], before["jobs"])

    def test_both_sites_down_leaves_the_file_alone(self):
        before = self.run_with(Site())
        with self.assertRaises(SystemExit):
            govt.run(self.config, self.data, get=Site(sr=True, fja=True))
        with open(os.path.join(self.data, "govt.json")) as f:
            self.assertEqual(json.load(f), before)

    def test_closed_jobs_are_left_out(self):
        known = {"closes": iso(-1), "opens": iso(-20)}
        self.assertFalse(govt.is_open(known, TODAY.isoformat()))
        self.assertTrue(govt.is_open({**known, "closes": iso(0)}, TODAY.isoformat()))  # the last day still counts
        self.assertTrue(govt.is_open({"closes": "", "opens": iso(9)}, TODAY.isoformat()))  # announced, last date to follow
        self.assertFalse(govt.is_open({"closes": "", "opens": iso(-9)}, TODAY.isoformat()))


if __name__ == "__main__":
    unittest.main()
