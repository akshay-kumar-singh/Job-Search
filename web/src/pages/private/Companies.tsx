import { useMemo, useRef } from 'react'
import type { Meta } from '../../types'
import { usePref } from '../../lib/storage'
import { scrollToTop, usePaged } from '../../lib/paging'
import { Search, Tick } from '../../components/Filters'
import { PageTitle } from '../../components/Layout'
import Icon from '../../components/Icon'
import Pagination from '../../components/Pagination'

// Links to a hiring system's board are careers pages; anything else is the company's website.
const CAREERS_HOSTS = /greenhouse\.io|lever\.co|ashbyhq\.com|smartrecruiters\.com|workable\.com/

/** Every fintech company that is followed (plus others that posted a fintech role this week), with a link to its careers page. */
export default function Companies({ meta, onShowJobs }: { meta: Meta; onShowJobs: (company: string, stretch: boolean) => void }) {
  const companies = useMemo(() => meta.fintech_companies ?? [], [meta])
  const [search, setSearch] = usePref('fintech-search', '')
  const [sector, setSector] = usePref('fintech-sector', 'all')
  const [hiringOnly, setHiringOnly] = usePref('fintech-hiring-only', false)
  const listTop = useRef<HTMLDivElement>(null)
  const names = useMemo(() => Object.fromEntries(meta.countries.map((c) => [c.key, c])), [meta])

  const sectors = useMemo(() => {
    const counts = new Map<string, number>()
    for (const c of companies) counts.set(c.sector, (counts.get(c.sector) ?? 0) + 1)
    return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
  }, [companies])
  const hiring = companies.filter((c) => c.open + c.stretch > 0).length
  const q = search.trim().toLowerCase()
  const shown = companies.filter(
    (c) => (sector === 'all' || c.sector === sector) && (!hiringOnly || c.open + c.stretch > 0) && (!q || `${c.name} ${c.sector}`.toLowerCase().includes(q)),
  )
  const paged = usePaged(shown, `${sector}|${hiringOnly}|${q}`, 12)

  return (
    <>
      <PageTitle title="Fintech companies">
        <p>
          The careers pages of {companies.filter((c) => c.followed).length} payments, banking, lending, investing and crypto companies are read every 6 hours. {hiring}{' '}
          {hiring === 1 ? 'company has' : 'companies have'} a job for you this week.
        </p>
      </PageTitle>
      <div ref={listTop} className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <div className="w-full sm:w-80">
          <Search value={search} onChange={setSearch} placeholder="Search a company" />
        </div>
        <select value={sector} onChange={(e) => setSector(e.target.value)} aria-label="Sector" className="field sm:w-60">
          <option value="all">All sectors ({companies.length})</option>
          {sectors.map(([name, count]) => (
            <option key={name} value={name}>
              {name} ({count})
            </option>
          ))}
        </select>
        <Tick label="Only with a job for me" checked={hiringOnly} onChange={setHiringOnly} />
      </div>
      <p className="mb-3 mt-4 text-[0.9375rem] text-muted" role="status">
        {shown.length > paged.items.length ? `${paged.from} to ${paged.to} of ` : ''}
        {shown.length} compan{shown.length === 1 ? 'y' : 'ies'}
      </p>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {paged.items.map((c) => (
          <li key={c.name} className="card flex flex-col p-4 sm:p-5">
            <h2 className="text-lg font-bold leading-snug wrap-anywhere">{c.name}</h2>
            <p className="text-[0.9375rem] text-muted">
              {c.sector}
              {!c.followed && <span title="Not followed: it posted a fintech job for you this week"> · found this week</span>}
            </p>
            <p className="mt-2 flex flex-wrap gap-x-3 text-[0.9375rem]">
              {c.open > 0 && (
                <button type="button" onClick={() => onShowJobs(c.name, false)} className="link">
                  {c.open} job{c.open === 1 ? '' : 's'} for you
                </button>
              )}
              {c.stretch > 0 && (
                <button type="button" onClick={() => onShowJobs(c.name, true)} className="link">
                  {c.stretch} stretch job{c.stretch === 1 ? '' : 's'}
                </button>
              )}
              {c.open + c.stretch === 0 && <span className="text-faint">No job for you this week</span>}
              {c.countries.length > 0 && (
                <span title={c.countries.map((k) => names[k]?.name ?? k).join(', ')}>{c.countries.map((k) => names[k]?.flag ?? '').join(' ')}</span>
              )}
            </p>
            {c.url && (
              <p className="mt-auto pt-4">
                <a href={c.url} target="_blank" rel="noopener" className="btn btn-secondary">
                  {CAREERS_HOSTS.test(c.url) ? 'All its jobs' : 'Website'} <Icon name="external" className="size-4" />
                </a>
              </p>
            )}
          </li>
        ))}
      </ul>
      {shown.length === 0 && (
        <div className="card p-8 text-center text-muted">
          No company matches.{' '}
          <button
            type="button"
            onClick={() => {
              setSearch('')
              setSector('all')
              setHiringOnly(false)
            }}
            className="link"
          >
            Clear filters
          </button>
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
  )
}
