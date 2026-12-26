"""Age limits as real listings word them. Run with: python3 -m unittest discover -s collector"""
import unittest

from ages import days_in, read_age

BPSC = ["Minimum Age : 21 Years", "Maximum Age : 37 Male", "Maximum Age : 40 Female", "Age Relaxation Extra as per BPSC Rules Advt. No 27/2026."]
JE_AE = ["Minimum Age : 18 Years for JE & 21 Years for AE", "Maximum Age : 37 Years", "Maximum Age : 40 Years Female"]
TWO_GROUPS = ["Age Limit for All Other Post", "Minimum Age : 21 Years", "Maximum Age : 30 Years", "Age Limit Only for Assistant Manager Protocol & Security Service Post)", "Minimum Age : 25 Years", "Maximum Age : 40 Years"]
BANK = ["Minimum Age : NA", "Maximum Age : 28 Years for Other Post", "Maximum Age : 42 Years for Manager Post", "Maximum Age : 45 years for Senior Manager Post"]

# (lines, heading with the cut-off date, post, lowest age, highest age); two numbers when the listing does not say which is the post's
CASES = [
    (BPSC, "Age Limit as on 01/08/2026", "", [21], [37]),
    (JE_AE, "", "Junior Engineer (Civil)", [18], [37]),
    (JE_AE, "", "Assistant Engineer (Civil)", [21], [37]),
    (TWO_GROUPS, "", "General", [21], [30]),
    (TWO_GROUPS, "", "Assistant Manager Protocol & Security", [25], [40]),
    (BANK, "", "Officer (IT)", None, [28]),
    (BANK, "", "Senior Manager", None, [45]),
    (["Minimum Age : 18-20 Years (Post Wise)", "Maximum Age : 23-30 Years (Post Wise)"], "", "", [18, 20], [23, 30]),
    (["Minimum Age : 18 Years", "Maximum Age : 22 Years for Male", "Maximum Age : 25 Years for Female"], "", "", [18], [22]),
    (["Minimum Age : 15 Years", "Maximum Age : 22 Years for Fresher & 24 Years for Ex-ITI"], "", "", [15], [22]),
    (["Men: 18 to under 22 years; Women: 18 to under 25 years (as on 01-07-2026)"], "", "", [18], [22]),
    (["minimum age: 21 Years", "maximum age: 37 / 40 / 42 Years, Category-Wise"], "", "", [21], [37]),
    (["For Level-14 and above (Medical Superintendent), not exceeding 58 years"], "", "", None, [58]),
    (["On 31/12/2026, the candidate must not be less than 18 years and not more than 40 years old."], "", "", [18], [40]),
    (["Management Trainee : 21-28 Years.", "Manager Post : 24-30 Years."], "", "Management Trainee (IT)", [21], [28]),
    (["For All Other Post : 21-35 Years.", "For Sub Inspector Excise : 21-42 Years."], "", "Sub-Inspector Civil Police", [21], [35]),
    (["Minimum Age : 22 Years", "Maximum Age : 35 Years", "Maximum Age : 45 Years (Ex Serviceman)"], "", "", [22], [35]),
    (["Attained 18 years and not attained 22 years"], "", "", [18], [22]),
    (["Between eighteen and twenty five years"], "", "", [18], [25]),
    (["45 years", "40 years"], "", "", None, [40, 45]),
    (["18 to 32 Years or 21 to 32 Years (Post-wise), with applicable relaxation"], "", "", [18, 21], [32]),
    (["Fresh candidates: maximum 45 years; experienced candidates (incl ESM): maximum 55 years"], "", "", None, [45]),
    (["Minimum 18 years; maximum 35 + 5 years (General), 38 + 5 years (2A, 2B, 3A, 3B), 40 + 5 years (SC, ST, Category-1)"], "", "", [18], [40]),
    (["30 years for men and 35 years for women as on the date of interview, relaxable to SC/ST/OBC candidates as per rules."], "", "", None, [30]),
    (["Varies by category: 40 years (OM), 43 years (reserved categories), 42 years (Physically Challenged Person)"], "", "", None, [40]),
    (["Below 40 years as on 1 January 2026 (born not earlier than 2 January 1986); relaxable by up to 5 years for SC / ST candidates"], "", "", None, [40]),
    (["Must not have completed 65 years of age (as on 1 December 2026)"], "", "", None, [65]),
    (["Maximum age 28 years for General/ EWS, 31 years for OBC, 33 years for SC/ST"], "", "", None, [28]),
    (["the age limit is a minimum of 21 years and a maximum of 45 years."], "", "", [21], [45]),
    (["maximum 28 years (M.Sc based) or 30 years (M.Tech based). Interview: 06.01.2027. Pay: ₹56,100 per month."], "", "", None, [28, 30]),
    (["Age Limit : 40 Years for ST Only"], "", "", None, None),
    (["Varies by post"], "", "", None, None),
    (["Employees of all ages may apply"], "", "", None, None),
]


class Ages(unittest.TestCase):
    def test_limits(self):
        for lines, heading, post, lowest, highest in CASES:
            with self.subTest(lines=lines, post=post):
                limit = read_age(lines, heading, post)
                self.assertEqual((limit.get("min"), limit.get("max")), (lowest, highest))

    def test_the_day_the_age_is_counted_on(self):
        self.assertEqual(read_age(BPSC, "Age Limit as on 01/08/2026", "")["on"], "2026-08-01")
        self.assertNotIn("on", read_age(["Up to 35 years"], "", ""))

    def test_days(self):
        for text, day in [("31/12/2026", "2026-12-31"), ("17-01-2027", "2027-01-17"), ("9 January 2027", "2027-01-09"), ("01.12.2026", "2026-12-01")]:
            with self.subTest(text=text):
                self.assertEqual(days_in(f"Last date: {text}"), [day])


if __name__ == "__main__":
    unittest.main()
