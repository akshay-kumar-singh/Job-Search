import type { GovtJobs } from '../../lib/useGovtJobs'
import { clock, nextRun, timeAgo } from '../../lib/format'
import { Link } from '../../lib/router'
import Answers from '../../components/Answers'
import { PageTitle } from '../../components/Layout'

export default function GovtHelp({ govt }: { govt: GovtJobs }) {
  const { data } = govt
  const link = (url: string, name: string) => (
    <a key={url} href={url} target="_blank" rel="noopener" className="link">
      {name}
    </a>
  )
  return (
    <>
      <PageTitle title="How the government jobs work">
        <p>A program reads the open government jobs, and this page checks each one against your details. You apply yourself, on the official site.</p>
      </PageTitle>
      <Answers
        items={[
          {
            question: 'When is a job “eligible”?',
            answer: (
              <>
                <p>Only when everything the listing asks for is met by your details:</p>
                <ul>
                  <li><b>Age</b>, counted on the date the notification names, for the general category without relaxation.</li>
                  <li><b>Education</b>: the degree, branch, 12th subjects and minimum marks.</li>
                  <li><b>Category</b>: at least one general seat (or EWS, if you ticked the certificate). Posts where every seat is reserved are left out.</li>
                  <li><b>Place</b>: all-India jobs and jobs of your home state.</li>
                  <li><b>Experience</b>: none is asked. A GATE or NET score, a licence or a certificate counts only if you ticked it.</li>
                  <li><b>Last date</b>: not over yet.</li>
                </ul>
                <p>If one job has several posts, you see only the posts that fit you.</p>
              </>
            ),
          },
          {
            question: 'What does “Check yourself” mean?',
            answer: (
              <p>
                Nothing rules you out, but the listing leaves something open: no age limit is printed, some experience is asked, or the post belongs to another state. The
                yellow box on each job says exactly what to look up. Rather than guess, the site asks you.
              </p>
            ),
          },
          {
            question: 'A job I know is missing. Why?',
            answer: (
              <p>
                Search for it on the <Link to="/govt" className="link">Eligible</Link> page. If it is open but not for you, it appears under the results with the reason, such as
                the age limit. If it is not there at all, the two sites below do not list it yet.
              </p>
            ),
          },
          {
            question: 'Where do the jobs come from, and how often?',
            answer: (
              <>
                <p>
                  From {link('https://www.sarkariresult.com/', 'SarkariResult')} and {link('https://www.freejobalert.com/', 'FreeJobAlert')}, which collect the notifications of
                  central and state recruiters: SSC, UPSC, railways, banks, defence, PSUs, universities and state commissions. When both have a job, both are read and must agree.
                </p>
                <p>
                  Every 6 hours.{' '}
                  {data && (
                    <>
                      Last time {timeAgo(data.updated)}: {data.checked.toLocaleString('en-IN')} open jobs. Next around {clock(nextRun())}.
                    </>
                  )}
                  {data?.sources.some((s) => !s.ok) && ` ${data.sources.filter((s) => !s.ok).map((s) => s.name).join(' and ')} could not be read last time.`}
                </p>
              </>
            ),
          },
          {
            question: 'Can I trust it?',
            answer: (
              <p>
                It is careful, but it reads what other sites wrote about the notification. Mistakes happen on both sides. Before you pay a fee or send a form, open the official
                notification and read the age, qualification and category lines yourself.
              </p>
            ),
          },
          {
            question: 'Who sees my details?',
            answer: (
              <p>
                Only you. The published job data says what each job asks for and nothing about you. The checking happens in your browser. Your details are kept in this browser and,
                with your applications, in a private online copy that needs your secret link.
              </p>
            ),
          },
          ...(data?.official_sites.length
            ? [
                {
                  question: 'Official sites to look at yourself',
                  answer: <p className="flex flex-wrap gap-x-5 gap-y-2">{data.official_sites.map(([name, url]) => link(url, name))}</p>,
                },
              ]
            : []),
        ]}
      />
    </>
  )
}
