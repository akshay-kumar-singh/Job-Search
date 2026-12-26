"""Qualifications as real listings word them. Run with: python3 -m unittest discover -s collector"""
import unittest

from eligibility import read_experience, read_needs


def brief(needs):
    """Conditions as one line: "&" joins what is all needed, "|" what can be chosen from."""
    def one(c):
        name = {"degree": f"degree {c.get('kind') or 'any kind'} in {', '.join(c.get('in', []))}", "experience": f"{c.get('years')} years"}.get(c["need"], c.get("name") or c["need"])
        return name + (f" with {', '.join(c['with'])}" if c.get("with") else "") + (f" {c['percent']:g}%" if c.get("percent") else "")
    return " & ".join(" | ".join(" + ".join(map(one, way)) for way in clause) for clause in needs)


CASES = [
    ("Bachelor Degree in Any Stream from Any Recognized University in India.", "degree any kind in any"),
    ("Bachelor Degree in Any Stream with Minimum 60% Marks (SC/ST: 55%)", "degree any kind in any 60%"),
    ("B.E. / B.Tech in Computer Science / IT with 60% marks from a recognised university", "degree btech in computer 60%"),
    ("Bachelor's Degree in Engineering (Computer Science/ IT) or MCA", "degree btech in computer | Master's degree"),
    ("Graduation in Computer Science / BCA / B.Sc (IT) / B.Tech (CS/IT)", "degree any kind in computer | degree bca in computer | degree bsc in computer | degree btech in computer"),
    ("Bachelor Degree in Agriculture / Horticulture / Food Science / IT / CS / ECE", "degree any kind in agriculture, food, computer, electronics"),
    ("Bachelor Degree in IoT/ Electronics/ Artificial Intelligence/ Computer Science/IT or equivalent from Govt. recognized University/Institute.", "degree any kind in computer, electronics"),
    ("Bachelor's Degree in Natural or Agricultural Sciences", "degree any kind in science, agriculture"),
    ("Essential Qualification of Graduate Degree in Engineering or Technology or Medicine from a recognized University", "degree btech in engineering | a medical qualification"),
    ("B.Tech in any branch", "degree btech in engineering"),
    ("Degree in Law (LLB) from a recognised university", "degree law in law"),
    ("Graduate in any discipline. Desirable: MBA", "degree any kind in any"),
    ("10+2 Intermediate with Physics, Chemistry and Mathematics with 50% marks", "class12 with physics, chemistry, maths 50%"),
    ("Class 10th High School Exam from Any Recognized Board", "class10"),
    ("Class 08 pass and skilled in cooking.", "class8"),
    ("Bachelor of Engineering with valid GATE score", "degree btech in engineering + gate"),
    ("Bachelor degree in any discipline with CCC certificate", "degree any kind in any + ccc"),
    ("Intermediate (10+2) and valid UPSSSC PET 2025 score card", "class12 + upsssc-pet"),
    ("B.Com / M.Com with Tally", "degree bcom in commerce + tally | Master's degree + tally"),
    ("Bachelor Degree with B.Ed", "degree any kind in any + B.Ed or another teaching qualification"),
    ("M.E./M.Tech in Computer Science", "Master's degree"),
    ("Diploma in Civil Engineering", "a diploma"),
    ("Chartered Accountant (CA) / ICWA", "CA, CS or CMA"),
    ("MBBS Degree and registered with State Medical Council", "a medical qualification + a professional registration"),
    ("Post: FTTH Technician\nVacancies: 20\nITI in any trade", "an ITI certificate"),
    ("Master's degree in Social Work with 2 years of experience", "Master's degree + 2 years"),
    ("Graduate with proficiency in local language", "degree any kind in any + local"),
    ("Applicants with one year or more of job experience after completing their educational qualification are not eligible", "fresher"),
    ("Working knowledge of computers", "computer"),
    ("Must be able to climb a rope", "physical"),
    ("Good communication skills", ""),
    ("Experience should be from a recognised institution", ""),
    # What is not understood is never taken as met.
    ("Bachelor's degree with a valid certificate of the Wonder Institute", None),
]


class Qualifications(unittest.TestCase):
    def test_wordings(self):
        for text, expected in CASES:
            with self.subTest(text=text):
                got = brief(read_needs(text))
                if expected is None:
                    self.assertIn("unclear", got)
                else:
                    self.assertEqual(got, expected)

    def test_experience(self):
        """Years asked for; None = asked but not how long; -1 = not asked, or only wished for."""
        for text, years in [
            ("Essential: 2 years experience in the relevant field", 2), ("At least two years' post qualification experience", 2), ("6 months experience", 0.5), ("1-3 years", 1),
            ("Experience in web development", None), ("No experience required", -1), ("Freshers can apply", -1), ("", -1),
            ("Desirable: 2 years of experience in genetic counselling", -1), ("Candidates with prior experience will be preferred", -1),
        ]:
            with self.subTest(text=text):
                self.assertEqual(read_experience(text), years)

    def test_long_text_is_cut_between_words(self):
        (clause,) = read_needs("Knowledge of " + "handmade zithers and " * 30)
        text = next(c["text"] for way in clause for c in way if c["need"] == "unclear")
        self.assertLessEqual(len(text), 201)
        self.assertRegex(text, r"(?:handmade|zithers|and)…$")


if __name__ == "__main__":
    unittest.main()
