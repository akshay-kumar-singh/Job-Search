import { useMemo, useRef, useState } from 'react'
import type { GovtJob, Profile } from '../../types'
import { GOVT } from '../../types'
import type { JobMatch, Level } from '../../lib/eligibility'
import { jobLinks, LEVEL_NAMES, placeOf, TYPE_NAMES } from '../../lib/govt'
import { timeAgo } from '../../lib/format'
import { scrollToTop, usePaged } from '../../lib/paging'
import { Link } from '../../lib/router'
import { usePref, type Saved } from '../../lib/storage'
import type { GovtJobs } from '../../lib/useGovtJobs'
import { Choice, FilterButton, FilterColumn, Pick, Search, SortBy, Tick } from '../../components/Filters'
import { PageTitle } from '../../components/Layout'
import ListSkeleton from '../../components/ListSkeleton'
import Pagination from '../../components/Pagination'
import GovtCard from './GovtCard'

type Sort = 'regular' | 'last-date' | 'newest' | 'seats' | 'easiest'
const LEVELS: Level[] = ['graduate', '12th', '10th']
const TYPES: GovtJob['type'][] = ['Regular', 'Contract', 'Apprentice']

const byLastDate = (a: JobMatch, b: JobMatch) => (a.job.closes || '9999').localeCompare(b.job.closes || '9999')
const openChecks = (m: JobMatch) => m.checks.filter((c) => c.verdict === 'ask').length
const regularFirst = (a: JobMatch, b: JobMatch) => Number(b.job.type === 'Regular') - Number(a.job.type === 'Regular')
const SORTS: Record<Sort, (a: JobMatch, b: JobMatch) => number> = {
  regular: (a, b) => regularFirst(a, b) || byLastDate(a, b),
  'last-date': byLastDate,
  newest: (a, b) => b.job.listed.localeCompare(a.job.listed) || byLastDate(a, b),
  seats: (a, b) => (b.seats ?? -1) - (a.seats ?? -1) || byLastDate(a, b),
  easiest: (a, b) => openChecks(a) - openChecks(b) || regularFirst(a, b) || byLastDate(a, b),
}
/** The page to come back to later for the admit card and the result. */
const homeOf = (job: GovtJob) => (jobLinks(job).apply ?? jobLinks(job).read).url
const textOf = (m: JobMatch) => `${m.job.title} ${m.job.org} ${m.job.place} ${m.job.location} ${m.job.posts.map((p) => p.name).join(' ')}`.toLowerCase()

interface Props {
  view: 'eligible' | 'check'
  govt: GovtJobs
  profile: Profile
  saved: Saved
  search: string // shared by both lists
  onSearch: (search: string) => void
}

export default function GovtList({ view, govt, profile, saved, search, onSearch }: Props) {
  const checking = view === 'check'
  const list = checking ? govt.toCheck : govt.eligible
  const [level, setLevel] = usePref<Level | 'all'>(`govt-level-${view}`, 'all')
  const [type, setType] = usePref<GovtJob['type'] | 'all'>(`govt-type-${view}`, 'all')
  const [sector, setSector] = usePref(`govt-sector-${view}`, 'all')
  const [ownOnly, setOwnOnly] = usePref(`govt-own-${view}`, false)
  const [hideTracked, setHideTracked] = usePref('hide-applied', true)
  const [sort, setSort] = usePref<Sort>(`govt-sort-${view}`, checking ? 'easiest' : 'regular')
  const [opened, setOpened] = useState<Set<string>>(() => new Set())
  const listTop = useRef<HTMLDivElement>(null)

  const q = search.trim().toLowerCase()
  const { apps } = saved
  const pool = useMemo(() => list.filter((m) => (!hideTracked || !apps[m.job.id]) && (!q || q.split(/\s+/).every((w) => textOf(m).includes(w)))), [list, hideTracked, apps, q])
  const fits = (m: JobMatch, skip = '') =>
    (skip === 'level' || level === 'all' || m.level === level) &&
    (skip === 'type' || type === 'all' || m.job.type === type) &&
    (skip === 'sector' || sector === 'all' || m.job.sector === sector) &&
    (skip === 'own' || !ownOnly || m.ownSubject)
  const shown = pool.filter((m) => fits(m)).sort(SORTS[sort])
  const count = (skip: string, test: (m: JobMatch) => boolean) => pool.filter((m) => fits(m, skip) && test(m)).length

  const sectors = [...new Set(list.map((m) => m.job.sector))].sort((a, b) => a.localeCompare(b))
  const paged = usePaged(shown, [view, q, level, type, sector, ownOnly, hideTracked, sort].join('|'))
  const active = [level !== 'all', type !== 'all', sector !== 'all', ownOnly].filter(Boolean).length
  const clear = () => {
    setLevel('all')
    setType('all')
    setSector('all')
    setOwnOnly(false)
  }
  // What else a search finds: jobs on the other list, and open jobs that are not for this person.
  const found = (jobs: JobMatch[]) => (q.length > 2 ? jobs.filter((m) => q.split(/\s+/).every((w) => textOf(m).includes(w))) : [])
  const onOtherList = found(checking ? govt.eligible : govt.toCheck).length
  const notForYou = found(govt.others)

  const filters = (
    <>
      <Choice
        label="Qualification asked"
        value={level}
        onChange={setLevel}
        options={[
          { value: 'all' as const, label: 'Any level', count: count('level', () => true) },
          ...LEVELS.map((v) => ({ value: v, label: LEVEL_NAMES[v], count: count('level', (m) => m.level === v) })),
        ]}
      />
      <Choice
        label="Kind of job"
        value={type}
        onChange={setType}
        options={[
          { value: 'all' as const, label: 'All kinds', count: count('type', () => true) },
          ...TYPES.map((v) => ({ value: v, label: TYPE_NAMES[v], count: count('type', (m) => m.job.type === v) })).filter((o) => o.count || o.value === type),
        ]}
      />
      <Pick
        label="Sector"
        value={sector}
        onChange={setSector}
        options={[
          { value: 'all', label: 'All sectors', count: count('sector', () => true) },
          ...sectors.map((v) => ({ value: v, label: v, count: count('sector', (m) => m.job.sector === v) })),
        ]}
      />
      <div>
        {profile.degreeSubjects.length > 0 && <Tick label="Asks for my branch" checked={ownOnly} onChange={setOwnOnly} count={count('own', (m) => m.ownSubject)} />}
        <Tick label="Hide applied and hidden" checked={hideTracked} onChange={setHideTracked} />
      </div>
    </>
  )
  const filterProps = { active, shown: shown.length, onClear: clear }

  return (
    <>
      <PageTitle
        title={
          govt.data
            ? checking
              ? `${list.length} more jobs to check yourself`
              : `${list.length} government jobs you can apply for`
            : checking
              ? 'Jobs to check yourself'
              : 'Government jobs you can apply for'
        }
      >
        {checking ? (
          <p>
            Nothing rules you out here, but the listing leaves something open. Each job says what to look up in its notification. Some only need your height or a
            certificate added to{' '}
            <Link to="/govt/details" className="link">
              My details
            </Link>
            .
          </p>
        ) : (
          govt.data && (
            <p>
              {govt.data.checked.toLocaleString('en-IN')} open jobs checked against your age, education, marks, category and state. Updated {timeAgo(govt.data.updated)}.
            </p>
          )
        )}
      </PageTitle>

      {govt.loading ? (
        <ListSkeleton />
      ) : !govt.data ? (
        <NoData />
      ) : (
        <div className="lg:grid lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-8">
          <FilterColumn {...filterProps}>{filters}</FilterColumn>
          <section aria-label="Jobs">
            <div ref={listTop} className="flex gap-2">
              <Search value={search} onChange={onSearch} placeholder="Search a job, department or place" />
              <FilterButton {...filterProps}>{filters}</FilterButton>
            </div>
            <div className="mb-3 mt-4 flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
              <p className="text-[0.9375rem] text-muted" role="status">
                {shown.length === 0 ? 'No jobs' : shown.length > paged.items.length ? `${paged.from} to ${paged.to} of ${shown.length} jobs` : `${shown.length} job${shown.length === 1 ? '' : 's'}`}
                {q && ` for “${search.trim()}”`}
              </p>
              <SortBy
                value={sort}
                onChange={setSort}
                options={[
                  ...(checking ? [['easiest', 'Least to check first'] as [Sort, string]] : []),
                  ['regular', 'Regular jobs first'],
                  ['last-date', 'Closing soonest'],
                  ['newest', 'Newest first'],
                  ['seats', 'Most seats first'],
                ]}
              />
            </div>
            <div className="space-y-3">
              {paged.items.map((m) => (
                <GovtCard
                  key={m.job.id}
                  match={m}
                  today={govt.today}
                  tracked={apps[m.job.id]}
                  opened={opened.has(m.job.id)}
                  onOpen={() => setOpened((prev) => new Set(prev).add(m.job.id))}
                  onNotYet={() => setOpened((prev) => new Set([...prev].filter((id) => id !== m.job.id)))}
                  onTrack={(status) =>
                    saved.track(m.job.id, { company: m.job.org, title: m.job.title, location: placeOf(m.job), url: homeOf(m.job), country: GOVT }, status)
                  }
                  onStatus={(status) => saved.update(m.job.id, { status })}
                  onUntrack={() => saved.remove(m.job.id)}
                />
              ))}
            </div>
            {shown.length === 0 && (
              <div className="card p-8 text-center text-muted">
                {active ? (
                  <>
                    No job matches these filters.{' '}
                    <button type="button" onClick={clear} className="link">
                      Clear filters
                    </button>
                  </>
                ) : q ? (
                  'Nothing you can apply for matches this search.'
                ) : (
                  'You have dealt with every job here. New ones arrive every 6 hours.'
                )}
              </div>
            )}
            <Pagination
              page={paged.page}
              pages={paged.pages}
              onPage={(page) => {
                paged.setPage(page)
                scrollToTop(listTop.current)
              }}
            />
            {onOtherList > 0 && (
              <p className="card mt-3 p-4 sm:px-5">
                <Link to={checking ? '/govt' : '/govt/check'} className="link">
                  {onOtherList} more job{onOtherList === 1 ? '' : 's'} for “{search.trim()}” {checking ? 'you can apply for' : 'to check yourself'}
                </Link>
              </p>
            )}
            {notForYou.length > 0 && <NotForYou jobs={notForYou} />}
          </section>
        </div>
      )}
    </>
  )
}

/** Open jobs that match a search but not the person, each with the reason, so a missing job explains itself. */
function NotForYou({ jobs }: { jobs: JobMatch[] }) {
  return (
    <details className="card group mt-3">
      <summary className="flex items-center gap-2 p-4 font-semibold sm:px-5">
        {jobs.length} open job{jobs.length === 1 ? '' : 's'} you cannot apply for also match{jobs.length === 1 ? 'es' : ''}
        <span className="link ml-auto group-open:hidden">Show why</span>
      </summary>
      <ul className="space-y-3 border-t border-line p-4 text-[0.9375rem] sm:px-5">
        {jobs.slice(0, 15).map(({ job, checks }) => (
          <li key={job.id}>
            <a href={job.source.url} target="_blank" rel="noopener" className="font-semibold hover:text-accent">
              {job.title}
            </a>
            <span className="text-faint"> · {job.org}</span>
            <span className="block text-muted">{checks.find((c) => c.verdict === 'no')?.text ?? 'The listing says too little'}</span>
          </li>
        ))}
        {jobs.length > 15 && <li className="text-muted">and {jobs.length - 15} more. Type more of the name to narrow it down.</li>}
      </ul>
    </details>
  )
}

function NoData() {
  return (
    <div className="card p-6 text-muted">
      <p className="text-lg font-semibold text-ink">No government jobs here yet</p>
      <p className="mt-1">
        They are collected every 6 hours together with the private jobs. To collect them now, open the repository on GitHub, then Actions, Collect jobs, Run workflow. The
        first run takes about 10 minutes.
      </p>
    </div>
  )
}
