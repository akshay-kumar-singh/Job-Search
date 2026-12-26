# Job Search

A personal job finder with two halves, no server and no database. The first screen asks one thing, which jobs to see:

- **Private**: software jobs from the last 7 days, from company careers pages and job boards, scored by how well they fit my skills.
- **Govt**: open government jobs in India that I can really apply for, checked against my age, education, marks, category and
  state. A job whose last date has passed is never shown.

Every 6 hours a GitHub Action reads the sources and saves the jobs as JSON files in this repository. A small React app on
Netlify shows them, links to the place to apply, and keeps track of what I applied to.

- **Nothing to run, no API keys.** GitHub Actions does the collecting, a git branch holds the jobs, Netlify serves the page, and one
  small Netlify Function keeps applications and details in Netlify's built-in storage.
- **It never applies to anything.** It only reads public listings; you apply on the employer's site.
- **No personal details in the repository or the job data.** The app compares the jobs with your details in your own browser.

## How it works

```
main branch                                     data branch (rewritten on every run)
├── collector/jobbot.py  ── private jobs ──▶    ├── meta.json          last run, sources, counts, fintech companies
│   collector/config.json                       ├── jobs/<country>.json one file per country
│                                               ├── discovered.json    company boards found on Hacker News
├── collector/govt.py    ── government jobs ──▶ ├── govt.json          open government jobs and what each one asks for
│   collector/govt_config.json                  └── govt-pages.json    pages already read, so only new ones are opened
├── web/  (React app) ─── Netlify ───▶ page that fetches the data branch from GitHub when it loads
└── .github/workflows/collect.yml               runs both collectors every 6 hours
```

1. **Collect**: two Python programs (standard library only) read the sources. A failed source never stops a run, and if the
   government sites cannot be read, the last government list stays.
2. **Store**: the workflow saves the result to the `data` branch as a single commit, overwritten each run, so the repository
   doesn't grow. It reads the previous run first, so it knows which jobs are new.
3. **Show**: the app fetches the files straight from `raw.githubusercontent.com`. New jobs appear without redeploying the site.
4. **Track**: "Mark applied", the status (Applied, Interview, Offer, Rejected), notes and your details are saved in your browser and
   online: `web/netlify/functions/applications.mts` stores them in
   [Netlify Blobs](https://docs.netlify.com/build/data-and-storage/netlify-blobs/) (no setup or keys needed). Each browser gets a random
   secret key; **Applications → Use on another device** gives a private link that opens the same list, with the same details, on your
   phone. When two devices change the same thing, the newest change wins. **Download a copy** saves it as a file.

## Private jobs

- **Jobs**: roles asking for up to 2 years of experience, or 3 years as *a stretch*. Filter by posting date, match, visa notes,
  fintech and country; sort by newest or best match.
- Each job shows its score (Great, Good or Fair), the experience asked, salary when stated, matching skills, and for countries abroad
  a **visa note** ("Mentions visa sponsorship or relocation", "Says no visa sponsorship", "Asks for an existing right to work",
  "Asks for German", and for Singapore whether the pay meets the Employment Pass minimum).
- **Fintech companies**: 120+ payments, banking, lending, investing, crypto and insurance companies by sector, how many jobs each has
  for you, and a link to its careers page.
- **18 countries**: India, remote roles open to India, UAE, Saudi Arabia, Qatar, the Netherlands, Germany, Ireland, the UK, Sweden,
  Denmark, Switzerland, Luxembourg, Singapore, Japan, Australia, Canada and the United States. Pick one to also get links to LinkedIn,
  Indeed, Naukri and other sites that can't be read automatically, already filtered to the past week.
- After you open a posting, the card asks *Did you apply?* *Yes* moves it to **Applications**, which keeps it for good.

### Where they come from

| Source | Covers |
|---|---|
| Company career pages on Greenhouse, Lever, Ashby, SmartRecruiters and Workable | 360+ companies, e.g. Stripe, Razorpay, CRED, Groww, Airwallex, Adyen, Monzo, Coinbase, Spotify, Canva, Grab, Careem — 120+ of them fintechs |
| [Workable job search](https://jobs.workable.com) | Every company that hires through Workable: React, Node.js, full stack, frontend, JavaScript and software engineer searches in each country, last 7 days |
| [Amazon Jobs](https://www.amazon.jobs) | Frontend and SDE roles in each country |
| [Hacker News “Who is hiring?”](https://news.ycombinator.com/submitted?id=whoishiring) | Not a job source itself: every run, company boards linked from the latest thread are checked and the ones hiring in these countries are followed from then on |
| [MyCareersFuture](https://www.mycareersfuture.gov.sg) | Singapore's national job board (with salaries) |
| [Arbeitnow](https://www.arbeitnow.com) | Germany / EU jobs that offer visa sponsorship |
| [Cutshort](https://cutshort.io) | React, Node and frontend jobs in Bangalore |
| [Himalayas](https://himalayas.app), [Remotive](https://remotive.com), [Remote OK](https://remoteok.com) | Remote jobs open to India |

Only jobs posted in the last 7 days are kept (a job with no posting date counts from the day it was first found).
Company career pages list every open role, so a job that disappears from one is dropped as closed.

It can't read literally every job: LinkedIn, Indeed, Naukri, Bayt and SEEK block bots, and companies with their own
custom careers sites (or Workday) can't be read reliably.

**What counts as fintech:** a job at a company marked `"fintech": true` in the config, at a company that describes itself
as fintech (Workable search gives the company's description), or a posting that clearly is one (the word fintech, or two
signals such as payments platform, UPI, KYC, neobank, lending platform, crypto).

## Government jobs

The jobs come from [SarkariResult](https://www.sarkariresult.com/) and [FreeJobAlert](https://www.freejobalert.com/), which gather the
notifications of SSC, UPSC, railways, banks, defence, public companies, universities, courts and state commissions. When both
have a job, both are read and must agree. Every card links to the official notification and the official site when the listing gives them.

`collector/govt.py` reads what each post asks for: age limits and their cut-off date, qualification, branch, marks, experience,
certificates, seats per category, and who may apply. The app compares that with your details and puts every open job in one of three groups:

| | When |
|---|---|
| **Eligible** | Everything the listing asks for is met, and the last date has not passed |
| **Check yourself** | Nothing rules you out, but something is left open. The card says what to look up |
| Not shown | Something is not met. A search still tells you which rule it was |

| Rule | How it is checked |
|---|---|
| Age | From the date of birth, on the cut-off date of the notification, with the limit of the general category. No cut-off date: on the last date and 90 days later. No upper limit printed: check yourself |
| Education | Level, branch, 12th subjects and minimum marks (the higher bar for the general category, where there is one) |
| Category | At least one general seat, or EWS with a certificate. All seats reserved: not shown |
| State | All-India jobs and those of your own state. For residents only, or in a language you do not know: not shown. Other states where Hindi is enough: check yourself |
| Experience | More than you have: not shown. Less, or not clear: check yourself |
| Certificates | CCC, driving licence, GATE and so on count once you tick them. Not ticked: check yourself for common ones, not shown for the rest |
| Closed to outsiders | Deputation, departmental exams, retired staff, ex-servicemen and quotas are left out |

If a job has several posts, you see only the ones that fit. Typing, running or language tests are shown as notes.

**Its limits.** It reads what the two sites wrote about a notification, not the notification itself, so read the official one before you pay
a fee or send a form. Only the general category and EWS are worked out: seats and age relaxation for SC, ST, OBC and disabled
candidates are not. And `keep_for` in the config leaves out posts that no computer science graduate could apply for.

### Your details

The government half needs a date of birth, home state, marks, degree and so on. Fill in **My details** once, or press *Fill in from the
file* and choose a `my-details.json` like this (made-up) one:

```json
{
  "born": "2001-08-21",
  "gender": "female",
  "state": "Kerala",
  "ews": false,
  "class10": 81.2,
  "class12": 74,
  "class12Subjects": ["science", "physics", "chemistry", "maths"],
  "degreeKind": "btech",
  "degreeSubjects": ["computer"],
  "degreeMarks": 72.5,
  "degreeCgpa": 8.1,
  "workingSince": "2025-07",
  "heightCm": 162,
  "languages": ["malayalam"],
  "has": ["ccc", "licence"]
}
```

Kept in the main folder of the project, the file is ignored by git and read on its own by `npm run dev`. The codes for degrees, subjects
and languages are in `web/src/lib/profile.ts`, those for certificates in `web/src/lib/eligibility.ts`.

## Deploy

1. **Push this repository to GitHub** (public, so the page can read the data branch without a key).
2. **Collect once:** GitHub → *Actions* → *Collect jobs* → *Run workflow*. After that it runs every 6 hours on its own.
   It publishes with the built-in `GITHUB_TOKEN`; nothing to configure.
3. **Netlify:** *Add new site* → *Import an existing project* → GitHub → this repository. `netlify.toml` sets
   everything (base `web`, build `npm run build`, publish `dist`, Node 22), so just press *Deploy*.
4. **Open the site → Govt** and give your details once.

### When it runs

- **Every 6 hours** (cron `17 */6 * * *`: about 5:47 AM, 11:47 AM, 5:47 PM and 11:47 PM India time). GitHub starts
  scheduled runs when it has capacity, so a run can be late, sometimes by a few hours.
- **Any time you want:** GitHub → *Actions* → *Collect jobs* → *Run workflow* (**Check now on GitHub** on the website opens that page).
  A run takes a few minutes; the very first one takes about 10 minutes longer, to read every government job. The new jobs show up on
  the site 5–10 minutes later.

The page reads `https://raw.githubusercontent.com/akshay-kumar-singh/Job-Search/data`. If you fork this, change
`DEFAULT_DATA_URL` in `web/src/lib/api.ts` (or set `VITE_DATA_URL` in Netlify).

GitHub pauses scheduled workflows in a repository with no activity for 60 days. The data commits count as activity, but
if the schedule ever stops, re-enable it under *Actions*.

## Customise

Change a config file and push; the next run uses it.

**Private jobs**, `collector/config.json`:

| Key | Meaning |
|---|---|
| `title_include` / `title_exclude` | A job title must contain one of the first (whole words) and none of the second |
| `skills` | `{name, match, points}` — each skill found in the title or description adds its points to the fit score |
| `min_score` | Jobs below this fit score are left out (every job starts at 20; +15 if it asks ≤1 year, +8 otherwise) |
| `max_required_years` / `stretch_years` | Up to the first goes on *Jobs*, up to the second on *Stretch*, more is dropped |
| `max_posting_age_days` | Jobs posted longer ago than this are dropped, whatever the source (7 = fresh jobs only) |
| `target_employers` | Companies marked with ★ |
| `discover_boards` / `discover_per_run` | Find new company boards in the latest Hacker News “Who is hiring?” thread, and how many to check per run |
| `workers` | How many sources are read at the same time (each site also has its own small limit) |
| `countries` | Per country: `locations` words, optional `exclude` / `require` words, `nationality` and `citizens_only` phrases (those postings are dropped), `language`, `salary_floor`, and `boards` (the *More jobs in …* links) |
| `feeds` | Sources. Company boards: `{"ats": "greenhouse" \| "lever" \| "ashby" \| "smartrecruiters" \| "workable", "slug": …, "name": …}` — the slug is the company's name in its careers URL, e.g. `boards.greenhouse.io/<slug>`, `jobs.lever.co/<slug>`, `jobs.ashbyhq.com/<slug>`. Add `"fintech": true, "sector": "Payments"` to put a company in the Fintech section. Searches: `{"ats": "workable_search", "slug": "<search>", "location": "India"}` and `{"ats": "amazon", "slug": "<search>", "country": "IND"}` |

**Government jobs**, `collector/govt_config.json` (the patterns are regular expressions):

| Key | Meaning |
|---|---|
| `keep_for` | Subjects and kinds of degree worth publishing. Posts that need something else are left out |
| `national` | Employers whose jobs are open to all of India |
| `states` | How to recognise the state a job belongs to |
| `not_government` | Private employers that the two sites also list; these are dropped |
| `sectors` | Name and pattern of each choice in the *Sector* filter |
| `official_sites` | The links at the end of *How it works* |
| `max_pages_per_run` / `index_pages` | How many pages one run may open, and how many list pages of SarkariResult to look through |

When you change how pages are read (`govt.py`, `ages.py`, `eligibility.py`), raise `READER` in `govt.py`, so that pages already read are read again.

## Run locally

```bash
cd web
npm install
npm run dev          # http://localhost:5173, with the jobs published on GitHub
```

It also picks up `my-details.json`, and `data/govt.json` when that is newer than the published one. To collect on your computer:

```bash
python3 collector/govt.py --data data                                    # government jobs, about 10 minutes the first time
python3 collector/jobbot.py --config collector/config.json --data data   # private jobs
cd web && cp -R ../data public/data && VITE_DATA_URL=/data npm run dev   # the app, reading only your local data
```

Everything is written to `data/`, which git ignores. Online saving runs as a Netlify Function, so it works on Netlify (or with
`npx netlify dev`). With plain `npm run dev` the app says it couldn't reach the server and keeps your list in the browser.

### Tests

```bash
python3 -m unittest discover -s collector   # reading pages: ages, qualifications, seats, whole runs
cd web && npm test                          # matching rules, saving, links (Node 22.18 or newer)
```

## Notes

- Be gentle with the sources: one run every 6 hours plus the ones you start, a few requests at a time, and a government page is only
  opened again when it has changed.
- Remote OK asks that each job links back to its page there, which the app does.
- Scoring is keyword matching: tune `skills` and the title lists to your own profile.

## License

[MIT](LICENSE)
