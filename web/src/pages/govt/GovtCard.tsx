import { useState } from 'react'
import type { GovtJob } from '../../types'
import type { Check, JobMatch, PostMatch } from '../../lib/eligibility'
import { niceDay } from '../../lib/eligibility'
import { daysTo, isFresh, jobLinks, placeOf, timeLeft, TYPE_NAMES, type JobLink } from '../../lib/govt'
import { hostOf } from '../../lib/format'
import CardActions, { type Tracking } from '../../components/CardActions'
import Icon from '../../components/Icon'

const format = (day: string, options: Intl.DateTimeFormatOptions) => new Date(`${day}T00:00:00Z`).toLocaleDateString('en-IN', { ...options, timeZone: 'UTC' })
const words = (text: string) => text.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean)
const MODES: Record<string, string> = { 'Walk-in': 'Walk-in interview', Offline: 'Apply by post' }

/** The last date as a leaf of a calendar: amber in the last week, red in the last three days. */
function LastDate({ job, today }: { job: GovtJob; today: string }) {
  const day = job.closes || job.opens
  const left = daysTo(day, today)
  const colour = !job.closes || job.opens > today ? 'bg-muted' : left <= 3 ? 'bg-bad' : left <= 7 ? 'bg-warn' : 'bg-accent'
  return (
    <div className="hidden w-21 shrink-0 self-start overflow-hidden rounded-xl border border-line text-center sm:block">
      <div className={`py-0.5 text-[0.8125rem] font-semibold text-white ${colour}`}>{format(day, { month: 'short' })}</div>
      <div className="pt-1 text-2xl font-bold leading-8 tabular-nums">{Number(day.slice(8))}</div>
      <div className="pb-1.5 text-xs leading-4 text-muted">{!job.closes ? 'opens' : left <= 0 ? 'last day' : `${left} day${left === 1 ? '' : 's'} left`}</div>
    </div>
  )
}

const LOOK = { yes: ['check', 'text-good'], ask: ['question', 'text-warn'], no: ['cross', 'text-bad'] } as const

function CheckLine({ check, topic }: { check: Check; topic?: boolean }) {
  const [icon, colour] = LOOK[check.verdict]
  return (
    <li className="flex items-start gap-1.5">
      <Icon name={icon} className={`mt-[0.2rem] size-4 ${colour}`} />
      <span className="min-w-0 wrap-anywhere">
        {topic && <span className="text-faint">{check.topic}: </span>}
        {check.text}
      </span>
    </li>
  )
}

function PostDetails({ match }: { match: PostMatch }) {
  return (
    <section className="border-t border-line pt-4">
      <h4 className="font-semibold wrap-anywhere">{match.post.name}</h4>
      <ul className="mt-2 grid gap-x-6 gap-y-1 text-[0.9375rem] md:grid-cols-2">
        {match.checks.map((c) => (
          <CheckLine key={c.text} check={c} topic />
        ))}
      </ul>
      {match.notes.length > 0 && <p className="mt-2 text-[0.9375rem] text-muted">Good to know: {match.notes.join('. ')}.</p>}
      {match.post.education && (
        <p className="mt-2 whitespace-pre-line text-[0.9375rem] text-muted wrap-anywhere">
          <span className="text-faint">In the listing: </span>
          {match.post.education}
        </p>
      )}
    </section>
  )
}

export default function GovtCard({ match, today, onOpen, ...tracking }: { match: JobMatch; today: string; onOpen: () => void } & Tracking) {
  const { job, posts, checks, verdict } = match
  const [expanded, setExpanded] = useState(false)
  const met = checks.filter((c) => c.verdict === 'yes')
  const toCheck = checks.filter((c) => c.verdict === 'ask')
  const best = posts[0].post.name
  // The post needs no line of its own when the title already says it.
  const inTitle = job.posts.length > 1 ? words(best).join() === words(job.title).join() : words(best).every((w) => words(job.title).includes(w))
  const { read, apply, form } = jobLinks(job)
  const place = placeOf(job)
  const notOpenYet = job.opens > today
  const facts = [TYPE_NAMES[job.type], MODES[job.mode] ?? 'Apply online', job.fee === 'Free' ? 'No fee' : job.fee && `Fee ${job.fee}`, job.salary].filter(Boolean)
  const link = ({ label, url }: JobLink, primary: boolean, opens?: () => void) => (
    <a key={url} href={url} target="_blank" rel="noopener" onClick={opens} className={`btn ${primary ? 'btn-primary' : 'btn-secondary'}`}>
      {label} <Icon name="external" className="size-4" />
    </a>
  )
  // Something to look up, or no form to fill in online: reading comes first. Otherwise applying does.
  const readFirst = verdict === 'ask' || !apply || (!form && job.mode !== 'Online')
  const applyButton = apply && link(apply, !readFirst, form || job.mode === 'Online' ? onOpen : undefined)

  return (
    <article className="card p-4 sm:p-5">
      <div className="flex gap-4 sm:gap-5">
        <LastDate job={job} today={today} />
        <div className="min-w-0 flex-1">
          <div className="sm:flex sm:flex-row-reverse sm:items-start sm:justify-between sm:gap-4">
            <div className="mb-1.5 flex shrink-0 flex-wrap gap-1.5 empty:hidden sm:mb-0 sm:pt-0.5">
              {job.closes && (
                <span className={`tag sm:hidden ${daysTo(job.closes, today) <= 3 ? 'bg-bad-soft text-bad' : daysTo(job.closes, today) <= 7 ? 'tag-warn' : 'tag-accent'}`}>
                  Last date {format(job.closes, { day: 'numeric', month: 'short' })}, {timeLeft(job.closes, today).toLowerCase()}
                </span>
              )}
              {notOpenYet && <span className="tag tag-warn">Opens on {niceDay(job.opens)}</span>}
              {match.ownSubject && <span className="tag tag-accent">Your branch</span>}
              {isFresh(job, today) && <span className="tag tag-good">New</span>}
            </div>
            <div className="min-w-0">
              <h3 className="text-lg font-bold leading-snug wrap-anywhere">
                <button type="button" onClick={() => setExpanded(!expanded)} aria-expanded={expanded} className="text-left hover:text-accent">
                  {job.title}
                </button>
              </h3>
              <p className="mt-0.5 text-[0.9375rem] text-muted wrap-anywhere">
                {job.org}
                {place && (
                  <span className="text-faint max-sm:block">
                    <span className="max-sm:hidden"> · </span>
                    {place}
                  </span>
                )}
              </p>
            </div>
          </div>

          {!inTitle && (
            <p className="mt-3 wrap-anywhere">
              <span className="text-muted">{verdict === 'yes' ? 'You can apply for ' : 'The post for you: '}</span>
              <span className="font-semibold">{best}</span>
            </p>
          )}
          {toCheck.length > 0 && (
            <div className="mt-3 rounded-lg bg-warn-soft px-3.5 py-2.5 text-[0.9375rem]">
              <p className="font-semibold">Check first</p>
              <ul className="mt-1 space-y-1">
                {toCheck.slice(0, 4).map((c) => (
                  <CheckLine key={c.text} check={c} />
                ))}
                {toCheck.length > 4 && <li className="text-muted">and {toCheck.length - 4} more in Details</li>}
              </ul>
            </div>
          )}
          <ul className="mt-3 flex flex-col gap-x-4 gap-y-1 text-[0.9375rem] sm:flex-row sm:flex-wrap">
            {met.map((c) => (
              <CheckLine key={c.text} check={c} />
            ))}
          </ul>
          {posts.length > 1 && (
            <p className="mt-2 text-[0.9375rem] text-muted wrap-anywhere">
              Also {posts.slice(1, 3).map((p) => p.post.name).join(', ')}
              {posts.length > 3 && ` and ${posts.length - 3} more`}
            </p>
          )}
          <p className="mt-2 line-clamp-2 text-sm text-faint">{facts.join(' · ')}</p>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 space-y-4 rounded-xl bg-page p-4">
          <dl className="grid gap-x-6 gap-y-3 text-[0.9375rem] sm:grid-cols-3 [&_dd]:font-semibold [&_dd]:wrap-anywhere [&_dt]:text-faint">
            <div>
              <dt>Last date</dt>
              <dd>{job.closes ? `${niceDay(job.closes)}, ${timeLeft(job.closes, today).toLowerCase()}` : 'Not announced yet'}</dd>
            </div>
            {job.opens && (
              <div>
                <dt>{notOpenYet ? 'Applications open' : 'Opened'}</dt>
                <dd>{niceDay(job.opens)}</dd>
              </div>
            )}
            {job.exam && (
              <div>
                <dt>Exam</dt>
                <dd>{job.exam}</dd>
              </div>
            )}
            {job.fee && (
              <div>
                <dt>Fee, general category</dt>
                <dd>{job.fee === 'Free' ? 'No fee' : job.fee}</dd>
              </div>
            )}
            {job.total && (
              <div>
                <dt>Seats, all posts and categories</dt>
                <dd>{job.total.toLocaleString('en-IN')}</dd>
              </div>
            )}
            {job.salary && (
              <div className="sm:col-span-3">
                <dt>Pay</dt>
                <dd>{job.salary}</dd>
              </div>
            )}
          </dl>
          {posts.map((p, i) => (
            <PostDetails key={i} match={p} />
          ))}
          <p className="border-t border-line pt-3 text-sm text-muted">
            Read by a program from{' '}
            {[job.source, ...(job.other ? [job.other.source] : [])].map((s, i) => (
              <span key={s.url}>
                {i > 0 && ' and '}
                <a href={s.url} target="_blank" rel="noopener" className="link">
                  {s.name}
                </a>
              </span>
            ))}
            . Only the official notification counts, so read it before you apply or pay.
          </p>
        </div>
      )}

      <CardActions
        {...tracking}
        site={hostOf(apply?.url ?? read.url)}
        expanded={expanded}
        onExpand={() => setExpanded(!expanded)}
        links={
          <>
            {!readFirst && applyButton}
            {link(readFirst && read.label === 'Notification' ? { ...read, label: 'Read notification' } : read, readFirst)}
            {readFirst && applyButton}
          </>
        }
      />
    </article>
  )
}
