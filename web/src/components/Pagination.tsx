import { pageList } from '../lib/paging'
import Icon from './Icon'

interface Props {
  page: number
  pages: number
  onPage: (page: number) => void
}

/** ← Previous  1 … 4 5 6 … 12  Next →   (on a phone: ← Page 5 of 12 →) */
export default function Pagination({ page, pages, onPage }: Props) {
  if (pages <= 1) return null
  const go = (next: number) => onPage(Math.min(Math.max(1, next), pages))

  return (
    <nav aria-label="Pages" className="flex items-center justify-between gap-2 pt-3">
      <button type="button" onClick={() => go(page - 1)} disabled={page === 1} className="btn btn-secondary" aria-label="Previous page">
        <Icon name="left" className="size-4" /> <span className="hidden sm:inline">Previous</span>
      </button>
      <span className="text-[0.9375rem] text-muted sm:hidden">
        Page <b className="font-semibold text-ink">{page}</b> of {pages}
      </span>
      <ol className="hidden items-center gap-1 sm:flex">
        {pageList(page, pages).map((p, i) => (
          <li key={p === 'gap' ? `gap-${i}` : p}>
            {p === 'gap' ? (
              <span className="px-1.5 text-faint" aria-hidden>
                …
              </span>
            ) : (
              <button
                type="button"
                onClick={() => go(p)}
                aria-current={p === page ? 'page' : undefined}
                aria-label={`Page ${p}`}
                className={`h-10 min-w-10 rounded-lg px-2 font-semibold transition ${p === page ? 'bg-accent text-white' : 'text-muted hover:bg-sunken hover:text-ink'}`}
              >
                {p}
              </button>
            )}
          </li>
        ))}
      </ol>
      <button type="button" onClick={() => go(page + 1)} disabled={page === pages} className="btn btn-secondary" aria-label="Next page">
        <span className="hidden sm:inline">Next</span> <Icon name="right" className="size-4" />
      </button>
    </nav>
  )
}
