import { useMemo, useRef, useState } from 'react'
import { useQueries } from '@tanstack/react-query'
import type { CountrySummary, ListedJob, Meta } from '../../types'
import { fetchJobs } from '../../lib/api'
import { clock, companyKey, daysSince, isNew, nextRun, timeAgo } from '../../lib/format'
import { scrollToTop, usePaged } from '../../lib/paging'
import { usePref, type Saved } from '../../lib/storage'
import { Choice, FilterButton, FilterColumn, Search, SortBy, Tick } from '../../components/Filters'
import { PageTitle } from '../../components/Layout'
import ListSkeleton from '../../components/ListSkeleton'
import Pagination from '../../components/Pagination'
import Icon from '../../components/Icon'
import JobCard from './JobCard'

// GitHub's page for the job collection: "Run workflow" there fetches new jobs right away.
export const RUN_WORKFLOW_URL = 'https://github.com/akshay-kumar-singh/Job-Search/actions/workflows/collect.yml'

type Sort = 'newest' | 'fit'
export interface JobFilters {
  fintech: boolean // only jobs at fintech companies
  stretch: boolean // the jobs that ask for a little more experience
  within: number // posted in the last n days, 0 = the whole week
  minFit: number
  newOnly: boolean
  visa: 'all' | 'good' | 'no-warn'
}
export const NO_FILTERS: JobFilters = { fintech: false, stretch: false, within: 0, minFit: 0, newOnly: false, visa: 'all' }

// Regions in the order they are listed; groups not named here go under "Other".
const REGIONS: [string, string[]][] = [
  ['India and remote', ['Home', 'Remote']],
  ['Middle East', ['Middle East']],
  ['Europe', ['Europe']],
  ['Asia-Pacific', ['Asia-Pacific']],
  ['North America', ['North America']],
]
const day = (j: ListedJob) => j.posted || j.found.slice(0, 10)

interface CountryProps {
  countries: CountrySummary[]
  jobs: (c: CountrySummary) => number
  value: string
  onChange: (key: string) => void
}

function CountrySelect({ countries, jobs, value, onChange }: CountryProps) {
  const named = new Set(REGIONS.flatMap(([, groups]) => groups))
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} aria-label="Country" className="field sm:w-60">
      <option value="all">🌐 All countries ({countries.reduce((n, c) => n + jobs(c), 0)})</option>
      {[...REGIONS, ['Other', []] as [string, string[]]].map(([label, groups]) => {
        const list = countries.filter((c) => (label === 'Other' ? !named.has(c.group) : groups.includes(c.group)))
        return (
          list.length > 0 && (
            <optgroup key={label} label={label}>
              {list
                .sort((a, b) => jobs(b) - jobs(a) || a.name.localeCompare(b.name))
                .map((c) => (
                  <option key={c.key} value={c.key}>
                    {c.flag} {c.name} ({jobs(c)})
                  </option>
                ))}
            </optgroup>
          )
        )
      })}
    </select>
  )
}

interface Props {
  meta: Meta
  saved: Saved
  filters: JobFilters
  onFilters: (filters: JobFilters) => void
  company: string | null // only this company's jobs (picked on the fintech companies page)
  onClearCompany: () => void
}

export default function Jobs({ meta, saved, filters, onFilters, company, onClearCompany }: Props) {
  const { countries } = meta
  const byKey = useMemo(() => Object.fromEntries(countries.map((c) => [c.key, c])), [countries])
  const [savedCountry, setCountry] = usePref('view-country', 'all')
  const country: CountrySummary | undefined = company ? undefined : byKey[savedCountry] // undefined = all countries
  const [search, setSearch] = useState('')
  const [sort, setSort] = usePref<Sort>('sort-order', 'newest')
  const [hideTracked, setHideTracked] = usePref('hide-applied', true)
  const [opened, setOpened] = useState<Set<string>>(() => new Set())
  const listTop = useRef<HTMLDivElement>(null)
  const { apps } = saved

  const results = useQueries({
    queries: countries.map((c) => ({
      queryKey: ['jobs', c.key, meta.updated],
      queryFn: () => fetchJobs(c.key, meta.updated),
      enabled: !country || country.key === c.key,
    })),
    combine: (rs) => ({ data: rs.map((r) => r.data), loading: rs.some((r) => r.isLoading), error: rs.find((r) => r.error)?.error ?? null }),
  })

  // One list for the chosen view; a job found for two countries ("Stockholm / London") appears once.
  const jobs = useMemo(() => {
    const merged = new Map<string, ListedJob>()
    countries.forEach((c, i) => {
      if (country && c.key !== country.key) return
      for (const job of results.data[i] ?? []) {
        if (job.closed) continue
        const seen = merged.get(job.id)
        if (seen) seen.countryKeys.push(c.key)
        else merged.set(job.id, { ...job, countryKeys: [c.key] })
      }
    })
    return [...merged.values()]
  }, [countries, country, results.data])

  const abroad = country ? country.visa : countries.some((c) => c.visa)
  const q = search.trim().toLowerCase()
  const pool = useMemo(() => {
    const only = company ? companyKey(company) : ''
    return jobs.filter(
      (j) =>
        (!only || companyKey(j.company) === only) &&
        (!hideTracked || !apps[j.id]) &&
        (!q || q.split(/\s+/).every((w) => `${j.company} ${j.title} ${j.location} ${j.why}`.toLowerCase().includes(w))),
    )
  }, [jobs, company, hideTracked, apps, q])
  const fits = (j: ListedJob, f: JobFilters) =>
    j.stretch === f.stretch &&
    (!f.fintech || Boolean(j.fintech)) &&
    j.fit >= f.minFit &&
    (!f.within || (daysSince(day(j)) ?? 0) < f.within) &&
    (!f.newOnly || isNew(j.found)) &&
    (!abroad || f.visa === 'all' || (f.visa === 'good' ? j.visa_level === 'good' : j.visa_level !== 'warn'))
  /** How many jobs the list would have with one filter changed. */
  const count = (change: Partial<JobFilters>) => pool.filter((j) => fits(j, { ...filters, ...change })).length
  const set = (change: Partial<JobFilters>) => onFilters({ ...filters, ...change })

  const shown = pool
    .filter((j) => fits(j, filters))
    .sort((a, b) => (sort === 'newest' ? day(b).localeCompare(day(a)) || b.fit - a.fit : b.fit - a.fit || day(b).localeCompare(day(a))))
  const paged = usePaged(shown, [country?.key, company, q, JSON.stringify(filters), sort, hideTracked].join('|'))
  const active = (Object.keys(NO_FILTERS) as (keyof JobFilters)[]).filter((k) => filters[k] !== NO_FILTERS[k] && (k !== 'visa' || abroad)).length
  const clear = () => onFilters(NO_FILTERS)
  /** Jobs of a country in the chosen list, before the finer filters. */
  const listed = (c: CountrySummary) => (filters.fintech ? (filters.stretch ? c.fintech_stretch : c.fintech) : filters.stretch ? c.stretch : c.count) ?? 0

  const panel = (
    <>
      <Choice
        label="Experience asked"
        value={filters.stretch ? 'more' : 'fits'}
        onChange={(v) => set({ stretch: v === 'more' })}
        options={[
          { value: 'fits', label: `Up to ${meta.max_required_years} years`, count: count({ stretch: false }) },
          { value: 'more', label: `${meta.stretch_years} years, a stretch`, count: count({ stretch: true }) },
        ]}
      />
      <Choice
        label="Posted"
        value={filters.within}
        onChange={(within) => set({ within })}
        options={[
          { value: 0, label: 'This week', count: count({ within: 0 }) },
          { value: 3, label: 'Last 3 days', count: count({ within: 3 }) },
          { value: 1, label: 'Today', count: count({ within: 1 }) },
        ]}
      />
      <Choice
        label="Match with your skills"
        value={filters.minFit}
        onChange={(minFit) => set({ minFit })}
        options={[
          { value: 0, label: 'Any', count: count({ minFit: 0 }) },
          { value: 50, label: 'Good, 50 and up', count: count({ minFit: 50 }) },
          { value: 70, label: 'Great, 70 and up', count: count({ minFit: 70 }) },
        ]}
      />
      {abroad && (
        <Choice
          label="Visa, for jobs abroad"
          value={filters.visa}
          onChange={(visa) => set({ visa })}
          options={[
            { value: 'all' as const, label: 'Any', count: count({ visa: 'all' }) },
            { value: 'good' as const, label: 'Sponsorship mentioned', count: count({ visa: 'good' }) },
            { value: 'no-warn' as const, label: 'No visa warnings', count: count({ visa: 'no-warn' }) },
          ]}
        />
      )}
      <div>
        <Tick label="Fintech only" checked={filters.fintech} onChange={(fintech) => set({ fintech })} count={count({ fintech: true })} />
        <Tick label="New in the last 24 hours" checked={filters.newOnly} onChange={(newOnly) => set({ newOnly })} count={count({ newOnly: true })} />
        <Tick label="Hide applied and hidden" checked={hideTracked} onChange={setHideTracked} />
      </div>
    </>
  )
  const filterProps = { active, shown: shown.length, onClear: clear }

  return (
    <>
      <PageTitle title="Tech jobs that match your skills">
        <p>
          Software roles from the last {meta.max_posting_age_days ?? 7} days. Updated {timeAgo(meta.updated)}, next check around {clock(nextRun())}.{' '}
          <a
            href={RUN_WORKFLOW_URL}
            target="_blank"
            rel="noopener"
            title="Opens GitHub: press “Run workflow” there, then reload this page 5 to 10 minutes later"
            className="link whitespace-nowrap"
          >
            Check now on GitHub
          </a>
        </p>
      </PageTitle>

      <div className="lg:grid lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-8">
        <FilterColumn {...filterProps}>{panel}</FilterColumn>
        <section aria-label="Jobs">
          <div ref={listTop} className="flex flex-wrap gap-2">
            <Search value={search} onChange={setSearch} placeholder="Search a company, role or skill" />
            <FilterButton {...filterProps}>{panel}</FilterButton>
            {!company && <CountrySelect countries={countries} jobs={listed} value={country?.key ?? 'all'} onChange={setCountry} />}
          </div>
          {company && (
            <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg bg-accent-soft py-2 pl-3.5 pr-3 text-[0.9375rem]">
              <span className="mr-auto">
                Only jobs at <b className="font-semibold">{company}</b>
              </span>
              <button type="button" onClick={onClearCompany} className="link">
                Show all companies
              </button>
            </p>
          )}
          {results.loading ? (
            <div className="mt-4">
              <ListSkeleton />
            </div>
          ) : results.error ? (
            <p className="card mt-4 p-6 text-bad">Could not load the jobs: {results.error.message}</p>
          ) : (
            <>
              <div className="mb-3 mt-4 flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
                <p className="text-[0.9375rem] text-muted" role="status">
                  {shown.length === 0 ? 'No jobs' : shown.length > paged.items.length ? `${paged.from} to ${paged.to} of ${shown.length} jobs` : `${shown.length} job${shown.length === 1 ? '' : 's'}`}
                  {country && ` in ${country.name}`}
                  {q && ` for “${search.trim()}”`}
                </p>
                <SortBy
                  value={sort}
                  onChange={setSort}
                  options={[
                    ['newest', 'Newest first'],
                    ['fit', 'Best match first'],
                  ]}
                />
              </div>
              {filters.stretch && <p className="mb-3 text-[0.9375rem] text-muted">These ask for a bit more experience than you have. Worth a try when the rest fits well.</p>}
              <div className="space-y-3">
                {paged.items.map((job) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    countries={job.countryKeys.map((k) => byKey[k]).filter(Boolean)}
                    showCountry={!country}
                    tracked={apps[job.id]}
                    opened={opened.has(job.id)}
                    onOpen={() => setOpened((prev) => new Set(prev).add(job.id))}
                    onNotYet={() => setOpened((prev) => new Set([...prev].filter((id) => id !== job.id)))}
                    onTrack={(status) =>
                      saved.track(job.id, { company: job.company, title: job.title, location: job.location, url: job.url, country: job.countryKeys[0] }, status)
                    }
                    onStatus={(status) => saved.update(job.id, { status })}
                    onUntrack={() => saved.remove(job.id)}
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
                    'No job matches this search.'
                  ) : jobs.some((j) => j.stretch === filters.stretch && apps[j.id]) ? (
                    'You have dealt with every job here. New ones arrive with the next check.'
                  ) : (
                    `No new jobs ${company ? `at ${company}` : country ? `in ${country.name}` : ''} this week. They are checked every 6 hours.`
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
            </>
          )}

          {country && country.boards.length > 0 && (
            <section className="card mt-6 p-5">
              <h2 className="text-lg font-bold">More jobs in {country.name}</h2>
              <p className="mt-0.5 text-[0.9375rem] text-muted">These sites do not let programs read them, so look there yourself. The links are already filtered for you.</p>
              <ul className="mt-3 flex flex-wrap gap-2">
                {country.boards.map(([label, url]) => (
                  <li key={url}>
                    <a href={url} target="_blank" rel="noopener" className="btn btn-secondary">
                      {label} <Icon name="external" className="size-4" />
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </section>
      </div>
    </>
  )
}
