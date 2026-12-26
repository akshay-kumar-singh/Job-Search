import type { ReactNode } from 'react'
import { Link, usePath } from '../lib/router'
import Icon, { type IconName } from './Icon'

export type Area = 'private' | 'govt'
export interface NavItem {
  to: string
  label: string
  short: string // under the icon on a phone
  icon: IconName
  count?: number
}

/** The site's mark: one badge, half blue for private and half green for government jobs. */
export function Mark({ className = 'size-8' }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden className={className}>
      <path fill="var(--color-private)" d="M8 2h8v28H8a6 6 0 0 1-6-6V8a6 6 0 0 1 6-6z" />
      <path fill="var(--color-govt)" d="M16 2h8a6 6 0 0 1 6 6v16a6 6 0 0 1-6 6h-8z" />
      <path fill="none" stroke="#fff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" d="m9.5 16.5 4.5 4.5 8.5-9.5" />
    </svg>
  )
}

function AreaSwitch({ area }: { area: Area }) {
  const side = (value: Area, label: string) => (
    <Link
      to={`/${value}`}
      aria-current={area === value ? 'true' : undefined}
      className={`rounded-lg px-3.5 py-1.5 text-[0.9375rem] font-semibold transition ${area === value ? 'bg-accent text-white' : 'text-muted hover:text-ink'}`}
    >
      {label}
    </Link>
  )
  return (
    <div role="group" aria-label="Which jobs" className="flex rounded-xl bg-sunken p-1">
      {side('private', 'Private')}
      {side('govt', 'Govt')}
    </div>
  )
}

/** The frame around every page of a section: top bar, the section's pages (a bottom bar on small screens) and the content. */
export default function Layout({ area, nav, children }: { area: Area; nav: NavItem[]; children: ReactNode }) {
  const path = usePath()
  const help = `/${area}/help`
  const main = nav.filter((item) => item.to !== help)

  return (
    <div data-area={area} className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-20 border-b border-line bg-card">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 sm:gap-5 sm:px-6">
          <Link to="/" aria-label="Job Search, start page" className="flex items-center gap-2.5 rounded-lg text-lg font-bold tracking-tight">
            <Mark />
            <span className="hidden sm:inline">Job Search</span>
          </Link>
          <AreaSwitch area={area} />
          <nav aria-label="Pages" className="ml-auto hidden self-stretch lg:flex">
            {nav.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                aria-current={path === item.to ? 'page' : undefined}
                className={`flex items-center gap-1.5 border-b-2 px-3 pt-0.5 text-[0.9375rem] font-semibold transition ${
                  path === item.to ? 'border-accent text-ink' : 'border-transparent text-muted hover:text-ink'
                }`}
              >
                {item.label}
                {item.count ? <span className="tag">{item.count}</span> : null}
              </Link>
            ))}
          </nav>
          <Link to={help} aria-label="How it works" aria-current={path === help ? 'page' : undefined} className="btn btn-quiet ml-auto px-2 lg:hidden">
            <Icon name="info" className="size-6" />
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-28 pt-6 sm:px-6 sm:pt-8 lg:pb-16">{children}</main>

      <nav aria-label="Pages" className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-card pb-[env(safe-area-inset-bottom)] lg:hidden">
        <div className="mx-auto flex max-w-lg">
          {main.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              aria-current={path === item.to ? 'page' : undefined}
              className={`flex min-w-0 flex-1 flex-col items-center gap-0.5 py-2 text-xs font-semibold ${path === item.to ? 'text-accent' : 'text-muted'}`}
            >
              <Icon name={item.icon} className="size-6" />
              <span className="max-w-full truncate px-1">
                {item.short}
                {item.count ? ` ${item.count}` : ''}
              </span>
            </Link>
          ))}
        </div>
      </nav>
    </div>
  )
}

/** A page's title with a line of explanation under it. */
export function PageTitle({ title, children }: { title: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-6 max-w-3xl">
      <h1 className="text-[1.75rem] font-bold leading-tight sm:text-[2rem]">{title}</h1>
      {children && <div className="mt-2 text-muted">{children}</div>}
    </div>
  )
}
