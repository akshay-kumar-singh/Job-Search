import { useMemo, useRef, useState } from 'react'
import type { Application, CountrySummary, Status } from '../types'
import { GOVT, STATUSES } from '../types'
import { daysSince, isoDay, shortDate } from '../lib/format'
import type { Saved, SyncStatus } from '../lib/storage'
import { cleanState } from '../lib/sync'
import { scrollToTop, usePaged } from '../lib/paging'
import { PageTitle, type Area } from '../components/Layout'
import Pagination from '../components/Pagination'

const FOLLOW_UP_DAYS = 7

const SYNC_TEXT: Record<SyncStatus, string> = {
  saving: 'Saving online…',
  saved: 'Saved online, and safe if you clear this browser.',
  offline: 'Kept in this browser for now. It is saved online as soon as the server answers.',
}

/** The applications of one half of the site; both halves are kept in the same list. */
export const ofArea = (apps: Record<string, Application>, area: Area) => Object.values(apps).filter((a) => (a.job.country === GOVT) === (area === 'govt'))

export default function Applications({ area, saved, countries = [] }: { area: Area; saved: Saved; countries?: CountrySummary[] }) {
  const [filter, setFilter] = useState<Status | 'all'>('all')
  const listTop = useRef<HTMLDivElement>(null)
  const all = useMemo(() => ofArea(saved.apps, area).sort((a, b) => b.appliedOn.localeCompare(a.appliedOn)), [saved.apps, area])
  const inFilter = (value: Status | 'all') => all.filter((a) => (value === 'all' ? a.status !== 'Not interested' : a.status === value))
  const shown = inFilter(filter)
  const paged = usePaged(shown, filter)

  return (
    <>
      <PageTitle title="Your applications">
        <p>Every job you marked as applied stays here, even after it is gone from the lists.</p>
      </PageTitle>

      <div ref={listTop} role="group" aria-label="Status" className="no-scrollbar -mx-4 mb-4 flex gap-1.5 overflow-x-auto px-4 sm:mx-0 sm:flex-wrap sm:px-0">
        {(['all', ...STATUSES] as const).map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setFilter(value)}
            aria-pressed={filter === value}
            className={`btn shrink-0 ${filter === value ? 'btn-primary' : 'btn-secondary'}`}
          >
            {value === 'all' ? 'All' : value === 'Not interested' ? 'Hidden' : value}
            <span className="font-medium opacity-75">{inFilter(value).length}</span>
          </button>
        ))}
      </div>

      {shown.length > 0 ? (
        <ul className="space-y-3">
          {paged.items.map((a) => {
            const country = countries.find((c) => c.key === a.job.country)
            const days = daysSince(a.appliedOn) ?? 0
            return (
              <li key={a.id} className="card p-4 sm:p-5">
                <div className="flex flex-wrap items-start gap-x-4 gap-y-3">
                  <div className="min-w-0 flex-1 basis-72">
                    <h2 className="text-lg font-bold leading-snug wrap-anywhere">
                      <a href={a.job.url} target="_blank" rel="noopener" className="hover:text-accent">
                        {a.job.title}
                      </a>
                    </h2>
                    <p className="mt-0.5 text-[0.9375rem] text-muted wrap-anywhere">
                      <span className="font-semibold text-ink">{a.job.company}</span>
                      {(country || a.job.location) && (
                        <span className="max-sm:block">
                          <span className="max-sm:hidden"> · </span>
                          {country && `${country.flag} `}
                          {a.job.location}
                        </span>
                      )}
                    </p>
                    <p className="mt-1.5 flex flex-wrap items-center gap-2 text-[0.9375rem] text-faint">
                      {a.status === 'Not interested' ? 'Hidden' : 'Applied'} on {shortDate(a.appliedOn)}
                      {area === 'private' && a.status === 'Applied' && days >= FOLLOW_UP_DAYS && <span className="tag tag-warn">No reply for {days} days, follow up</span>}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <select
                      value={a.status}
                      onChange={(e) => saved.update(a.id, { status: e.target.value as Status })}
                      aria-label="Status"
                      className="field min-h-10 w-auto text-[0.9375rem]"
                    >
                      {STATUSES.map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                    <button type="button" onClick={() => saved.remove(a.id)} className="btn btn-quiet">
                      Remove
                    </button>
                  </div>
                </div>
                <textarea
                  key={a.updatedAt ?? a.appliedOn} // shows notes changed on another device
                  defaultValue={a.notes}
                  onBlur={(e) => e.target.value !== a.notes && saved.update(a.id, { notes: e.target.value })}
                  placeholder={area === 'govt' ? 'Notes: registration number, exam date, fee paid' : 'Notes: recruiter, interview date, salary'}
                  aria-label="Notes"
                  rows={1}
                  className="field mt-3 block resize-y field-sizing-content"
                />
              </li>
            )
          })}
        </ul>
      ) : (
        <div className="card p-8 text-center text-muted">
          {all.length && filter !== 'all' ? 'No application has this status.' : 'Nothing here yet. Press “Mark applied” on a job after you apply, and it shows up here.'}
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
      <Copies saved={saved} />
    </>
  )
}

/** Where the list is kept: the online copy, other devices and a file. */
function Copies({ saved }: { saved: Saved }) {
  const { apps, sync, deviceLink, importApps } = saved
  const [message, setMessage] = useState('')
  const [showLink, setShowLink] = useState(false)
  const [copied, setCopied] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)

  function exportFile() {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([JSON.stringify(apps, null, 2)], { type: 'application/json' }))
    link.download = `job-search-applications-${isoDay()}.json`
    link.click()
    URL.revokeObjectURL(link.href)
  }

  async function importFile(file: File) {
    try {
      const valid = cleanState({ apps: JSON.parse(await file.text()) })?.apps ?? {}
      importApps(valid)
      const n = Object.keys(valid).length
      setMessage(`Added ${n} application${n === 1 ? '' : 's'} from the file.`)
    } catch {
      setMessage('That file is not a copy downloaded from here.')
    }
  }

  return (
    <section className="card mt-6 p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <p className={`min-w-0 flex-1 basis-72 text-[0.9375rem] ${sync === 'offline' ? 'text-warn' : 'text-muted'}`} role="status">
          {SYNC_TEXT[sync]}
        </p>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setShowLink((v) => !v)} aria-expanded={showLink} className="btn btn-secondary">
            Use on another device
          </button>
          <button type="button" onClick={exportFile} className="btn btn-secondary">
            Download a copy
          </button>
          <button type="button" onClick={() => fileInput.current?.click()} className="btn btn-secondary">
            Add from a file
          </button>
          <input
            ref={fileInput}
            type="file"
            accept="application/json,.json"
            aria-label="Applications file"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0]
              if (file) void importFile(file)
              e.target.value = ''
            }}
          />
        </div>
      </div>
      {message && <p className="mt-3 font-semibold text-accent-strong">{message}</p>}
      {showLink && (
        <div className="mt-4 border-t border-line pt-4">
          <p className="font-semibold">Open this link once on your phone or other computer</p>
          <p className="mt-1 text-[0.9375rem] text-muted">
            That device then shows the same applications and details. Keep the link private, because anyone who has it can see and change them. Save it in your notes too: if you ever
            clear this browser, opening it brings everything back.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <input readOnly value={deviceLink} onFocus={(e) => e.target.select()} aria-label="Your private link" className="field min-w-0 flex-1 basis-60" />
            <button type="button" className="btn btn-primary" onClick={() => void navigator.clipboard?.writeText(deviceLink).then(() => setCopied(true), () => setCopied(false))}>
              {copied ? 'Copied' : 'Copy link'}
            </button>
            {typeof navigator.share === 'function' && (
              <button type="button" className="btn btn-secondary" onClick={() => navigator.share({ title: 'My job applications', url: deviceLink }).catch(() => {})}>
                Share
              </button>
            )}
          </div>
        </div>
      )}
    </section>
  )
}
