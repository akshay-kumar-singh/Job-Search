import { useState } from 'react'
import type { CountrySummary, ListedJob } from '../../types'
import { ago, hostOf, isNew, matchLabel, shortDate } from '../../lib/format'
import CardActions, { type Tracking } from '../../components/CardActions'
import Icon from '../../components/Icon'

const matchColour = (fit: number) => (fit >= 70 ? 'bg-good-soft text-good' : fit >= 50 ? 'bg-accent-soft text-accent-strong' : 'bg-sunken text-muted')
const VISA_TAG = { good: 'tag tag-good', warn: 'tag tag-warn', '': 'tag' }
const MATCH_HINT = 'How well the posting matches your skills, from 0 to 100'

interface Props extends Tracking {
  job: ListedJob
  countries: CountrySummary[] // the countries it was found for
  showCountry: boolean
  onOpen: () => void
}

export default function JobCard({ job, countries, showCountry, onOpen, ...tracking }: Props) {
  const [expanded, setExpanded] = useState(false)
  const onCompanySite = job.source === 'Company careers'
  const titleOnly = job.why.startsWith('Title match only')
  const skills = titleOnly || !job.why ? [] : job.why.split(', ')
  const visa = countries.some((c) => c.visa) ? job.visa : []
  const host = hostOf(job.url)

  return (
    <article className="card p-4 sm:p-5">
      <div className="flex gap-4 sm:gap-5">
        <div title={MATCH_HINT} className={`hidden w-21 shrink-0 self-start rounded-xl py-3 text-center sm:block ${matchColour(job.fit)}`}>
          <div className="text-2xl font-bold leading-7 tabular-nums">{job.fit}</div>
          <div className="text-xs font-semibold">{matchLabel(job.fit)} match</div>
        </div>
        <div className="min-w-0 flex-1">
          <div className="sm:flex sm:flex-row-reverse sm:items-start sm:justify-between sm:gap-4">
            <div className="mb-1.5 flex shrink-0 flex-wrap gap-1.5 sm:mb-0 sm:pt-0.5">
              <span title={MATCH_HINT} className={`tag font-semibold sm:hidden ${matchColour(job.fit)}`}>
                {job.fit} · {matchLabel(job.fit)} match
              </span>
              {isNew(job.found) && <span className="tag tag-good">New</span>}
            </div>
            <div className="min-w-0">
              <h3 className="text-lg font-bold leading-snug wrap-anywhere">
                <a href={job.url} target="_blank" rel="noopener" onClick={onOpen} className="hover:text-accent">
                  {job.title}
                </a>
              </h3>
              <p className="mt-0.5 text-[0.9375rem] text-muted wrap-anywhere">
                <span className="font-semibold text-ink">{job.company}</span>
                {job.target && (
                  <span className="text-warn" title="On your list of favourite employers">
                    {' '}
                    ★
                  </span>
                )}
                <span className="max-sm:block">
                  <span className="max-sm:hidden"> · </span>
                  {showCountry && countries.map((c) => `${c.flag} `)}
                  {job.location}
                  <span className="text-faint"> · {job.posted ? `Posted ${ago(job.posted)}` : `Found ${ago(job.found)}`}</span>
                </span>
              </p>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5">
            <span className="tag">{job.years === null ? 'Experience not stated' : `${job.years}+ years asked`}</span>
            {job.fintech && <span className="tag">{job.sector && job.sector !== 'Fintech' ? `Fintech: ${job.sector}` : 'Fintech'}</span>}
            {job.salary && <span className="tag">{job.salary}</span>}
            {visa.length > 0 && <span className={VISA_TAG[job.visa_level]}>{visa[0]}</span>}
          </div>
          <p className="mt-2.5 text-[0.9375rem] text-muted">
            {skills.length > 0 ? (
              <>
                <span className="text-faint">Your skills in it: </span>
                {skills.slice(0, 6).join(', ')}
                {skills.length > 6 && ` and ${skills.length - 6} more`}
              </>
            ) : (
              'Matched on the title only, the listing has no description.'
            )}
          </p>
        </div>
      </div>

      {expanded && (
        <dl className="mt-4 grid gap-x-6 gap-y-3 rounded-xl bg-page p-4 text-[0.9375rem] sm:grid-cols-3 [&_dd]:font-semibold [&_dd]:wrap-anywhere [&_dd]:first-letter:uppercase [&_dt]:text-faint">
          <div>
            <dt>Posted</dt>
            <dd>{job.posted ? `${shortDate(job.posted)}, ${ago(job.posted)}` : 'Date not given'}</dd>
          </div>
          <div>
            <dt>First seen here</dt>
            <dd>{ago(job.found)}</dd>
          </div>
          <div>
            <dt>Found on</dt>
            <dd>{onCompanySite ? "The company's careers page" : job.source}</dd>
          </div>
          {skills.length > 6 && (
            <div className="sm:col-span-3">
              <dt>All matching skills</dt>
              <dd>{skills.join(', ')}</dd>
            </div>
          )}
          {visa.length > 0 && (
            <div className="sm:col-span-3">
              <dt>Visa</dt>
              {visa.map((note) => (
                <dd key={note}>{note}</dd>
              ))}
            </div>
          )}
          <div className="sm:col-span-3">
            <dt>Apply link opens</dt>
            <dd>{host || job.url}</dd>
          </div>
        </dl>
      )}

      <CardActions
        {...tracking}
        site={host || (onCompanySite ? 'the company site' : job.source)}
        expanded={expanded}
        onExpand={() => setExpanded(!expanded)}
        links={
          <a href={job.url} target="_blank" rel="noopener" onClick={onOpen} className="btn btn-primary">
            Apply on {onCompanySite ? 'company site' : job.source} <Icon name="external" className="size-4" />
          </a>
        }
      />
    </article>
  )
}
