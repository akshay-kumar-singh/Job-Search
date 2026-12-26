import type { Meta } from '../../types'
import { clock, nextRun, timeAgo } from '../../lib/format'
import { Link } from '../../lib/router'
import Answers from '../../components/Answers'
import { PageTitle } from '../../components/Layout'
import { RUN_WORKFLOW_URL } from './Jobs'

export default function PrivateHelp({ meta }: { meta: Meta }) {
  const maxAge = meta.max_posting_age_days ?? 7
  const named = (prefix: string) => meta.sources.filter((s) => s.name.startsWith(prefix)).length
  const companyBoards = meta.company_boards ?? meta.sources.filter((s) => s.type === 'Company careers').length
  const workableSearches = named('Workable search')
  const amazonSearches = named('Amazon Jobs')
  const followed = (meta.fintech_companies ?? []).filter((c) => c.followed).length
  const failed = meta.sources.filter((s) => !s.ok)

  return (
    <>
      <PageTitle title="How the private jobs work">
        <p>
          A program checks {meta.sources.length} job sources every 6 hours, keeps the software jobs that fit you and gives each one a score. You apply yourself, on the employer's
          page.
        </p>
      </PageTitle>
      <Answers
        items={[
          {
            question: 'Which jobs do I see?',
            answer: (
              <ul>
                <li>Titles like Software Engineer or Developer, SDE, Frontend, Full Stack, React, Node.js, JavaScript, TypeScript, Web, UI or Backend Developer.</li>
                <li>No Senior, Staff, Lead, Manager, Intern, QA, Data, DevOps, Mobile, Java, .NET, Go or Angular roles.</li>
                <li>
                  Jobs that ask for up to {meta.max_required_years} years of experience or do not say. Under <b>Experience asked</b> you can also look at the ones that ask for{' '}
                  {meta.stretch_years} years. More than that is left out.
                </li>
                <li>Posted in the last {maxAge} days. Older ones disappear, but your applications stay.</li>
                <li>Jobs only open to citizens of another country, or that need a security clearance, are dropped.</li>
              </ul>
            ),
          },
          {
            question: 'What does the match score mean?',
            answer: (
              <>
                <p>
                  Every job starts at 20. Each of your skills found in the title or the description adds points. Asking for 1 year or less adds 15, asking for 2 to 3 years adds 8.
                  Jobs under {meta.min_score ?? 35} are not shown. From 70 it is a great match, from 50 a good one.
                </p>
                {meta.skills && (
                  <p className="flex flex-wrap gap-1.5">
                    {meta.skills.map(([name, points]) => (
                      <span key={name} className="tag">
                        {name} +{points}
                      </span>
                    ))}
                  </p>
                )}
                <p>It only counts words, so read the posting before you decide.</p>
              </>
            ),
          },
          {
            question: 'What happens when I press Apply?',
            answer: (
              <p>
                The original posting opens in a new tab: the company's own careers page, or the job board's page for that job. Nothing is ever sent for you. When you come back, the
                card asks if you applied. Press <b>Yes, I applied</b> and the job moves to your{' '}
                <Link to="/private/applications" className="link">
                  Applications
                </Link>
                .
              </p>
            ),
          },
          {
            question: 'How do I keep track of my applications?',
            answer: (
              <>
                <p>
                  Set the status as things move on (Applied, Interview, Offer or Rejected) and write notes. After 7 days without news, a job gets a reminder to follow up.
                </p>
                <p>
                  The list is saved online and in this browser. To see it on your phone, press <b>Use on another device</b> under your applications and open that link once on the
                  phone. The link is the key to your list, so keep it private.
                </p>
              </>
            ),
          },
          {
            question: 'What do the visa notes mean?',
            answer: (
              <ul>
                <li>
                  <b>Mentions visa sponsorship or relocation</b>: a good sign.
                </li>
                <li>
                  <b>Says no visa sponsorship, asks for an existing right to work, or asks for the local language</b>: probably not open to you. Check before you spend time on it.
                </li>
                <li>
                  <b>No mention of visa sponsorship</b>: true for most postings. Ask the recruiter.
                </li>
                <li>For Singapore the note says whether the pay reaches the Employment Pass minimum of S$5,600 a month.</li>
              </ul>
            ),
          },
          {
            question: 'What counts as fintech?',
            answer: (
              <>
                <p>
                  A job at one of the {followed || 'many'} fintech companies that are followed (Razorpay, CRED, Groww, Stripe, Adyen, Wise, Monzo and more), at a company that
                  calls itself fintech, a payments company or a neobank, or a posting that is clearly about payments, UPI, KYC, lending or cards.
                </p>
                <p>
                  <Link to="/private/companies" className="link">
                    Fintech companies
                  </Link>{' '}
                  lists all of them, with the number of jobs each has for you and a link to its careers page.
                </p>
              </>
            ),
          },
          {
            question: 'When do new jobs arrive?',
            answer: (
              <>
                <p>
                  Every 6 hours. The last update was {timeAgo(meta.updated)}, the next is around {clock(nextRun())}. GitHub, which runs it, sometimes starts a few hours late.
                  <b> New</b> marks jobs first seen in the last 24 hours.
                </p>
                <p>
                  To check right now,{' '}
                  <a href={RUN_WORKFLOW_URL} target="_blank" rel="noopener" className="link">
                    open the job collection on GitHub
                  </a>{' '}
                  and press <b>Run workflow</b>. Reload this page 5 to 10 minutes later.
                </p>
              </>
            ),
          },
          {
            question: 'Where do the jobs come from?',
            answer: (
              <ul>
                <li>
                  <b>{companyBoards} company careers pages</b>, among them Stripe, Razorpay, Airwallex, Adyen, Monzo, Spotify, Grab, Canva and Careem. They are read through the
                  hiring systems Greenhouse, Lever, Ashby, SmartRecruiters and Workable.
                </li>
                {workableSearches > 0 && (
                  <li>
                    <b>Workable's job search</b>, which covers every company hiring through Workable, for React, Node.js, full stack, frontend, JavaScript and software engineer
                    roles in each country.
                  </li>
                )}
                {amazonSearches > 0 && (
                  <li>
                    <b>Amazon's job search</b> for frontend and SDE roles in each country.
                  </li>
                )}
                <li>
                  <b>Job boards</b>: MyCareersFuture (Singapore's government board), Arbeitnow (jobs in Germany and Europe with visa sponsorship), Cutshort (Bangalore), and Himalayas,
                  Remotive and Remote OK (remote jobs open to India).
                </li>
                <li>
                  <b>New companies</b> are found in Hacker News' monthly “Who is hiring?” thread, and followed when they hire in your countries
                  {meta.discovered_boards ? ` (${meta.discovered_boards} so far)` : ''}.
                </li>
              </ul>
            ),
          },
          {
            question: 'Why not every job in the world?',
            answer: (
              <>
                <p>
                  No single place has every job. The careers pages that can be read are the ones on the big hiring systems, which covers most startups. Large companies with their own
                  systems, or on Workday, cannot be read reliably.
                </p>
                <p>
                  LinkedIn, Indeed, Naukri, Bayt and SEEK do not allow programs either. Choose a country on the Jobs page and you find links to these sites below the list, already
                  filtered to the last week. Few junior React and Node jobs are posted in any one week, so look there too.
                </p>
              </>
            ),
          },
          {
            question: `Did every source answer last time? ${meta.sources.length - failed.length} of ${meta.sources.length}`,
            answer: failed.length ? (
              <ul>
                {failed.map((s, i) => (
                  <li key={`${s.name}-${i}`} className="wrap-anywhere">
                    <b>{s.name}</b>: {s.error}
                  </li>
                ))}
              </ul>
            ) : (
              <p>Yes, all of them.</p>
            ),
          },
        ]}
      />
    </>
  )
}
