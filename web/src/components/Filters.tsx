import { useEffect, useId, useRef, useState, type ReactNode } from 'react'
import Icon from './Icon'

export interface Option<T> {
  value: T
  label: string
  count?: number
}

/** One question with a short list of answers, shown as rows with their number of jobs. */
export function Choice<T extends string | number>({ label, options, value, onChange }: { label: string; options: Option<T>[]; value: T; onChange: (value: T) => void }) {
  const name = useId()
  return (
    <fieldset>
      <legend className="mb-1.5 text-[0.9375rem] font-semibold">{label}</legend>
      <div className="-mx-2.5">
        {options.map((o) => (
          <label
            key={o.value}
            className="flex min-h-10 cursor-pointer items-center gap-2 rounded-lg px-2.5 text-[0.9375rem] text-muted hover:bg-sunken has-checked:bg-accent-soft has-checked:font-semibold has-checked:text-accent-strong has-focus-visible:outline-2 has-focus-visible:outline-accent lg:min-h-8.5"
          >
            <input type="radio" name={name} checked={o.value === value} onChange={() => onChange(o.value)} className="sr-only" />
            <span className="min-w-0 flex-1">{o.label}</span>
            {o.count !== undefined && <span className="text-sm font-medium tabular-nums opacity-80">{o.count}</span>}
          </label>
        ))}
      </div>
    </fieldset>
  )
}

/** The same as a drop-down, for a question with many answers. */
export function Pick<T extends string>({ label, options, value, onChange }: { label: string; options: Option<T>[]; value: T; onChange: (value: T) => void }) {
  return (
    <label className="block">
      <span className="mb-2 block text-[0.9375rem] font-semibold">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value as T)} className="field text-[0.9375rem]">
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
            {o.count !== undefined && ` (${o.count})`}
          </option>
        ))}
      </select>
    </label>
  )
}

export function Tick({ label, checked, onChange, count }: { label: ReactNode; checked: boolean; onChange: (checked: boolean) => void; count?: number }) {
  return (
    <label className="flex min-h-10 cursor-pointer items-center gap-2.5 text-[0.9375rem] lg:min-h-8.5">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="size-[1.15rem] shrink-0 accent-accent" />
      <span className="min-w-0 flex-1">{label}</span>
      {count !== undefined && <span className="text-sm text-faint tabular-nums">{count}</span>}
    </label>
  )
}

export function Search({ value, onChange, placeholder }: { value: string; onChange: (value: string) => void; placeholder: string }) {
  return (
    <div className="relative min-w-0 flex-1">
      <Icon name="search" className="pointer-events-none absolute left-3 top-1/2 size-5 -translate-y-1/2 text-faint" />
      <input type="search" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder} className="field pl-10 placeholder-shown:text-ellipsis" />
    </div>
  )
}

/** The order of a list, as plain text that opens the choices. */
export function SortBy<T extends string>({ value, options, onChange }: { value: T; options: [T, string][]; onChange: (value: T) => void }) {
  return (
    <label className="relative -mr-1 inline-flex items-center rounded-lg text-[0.9375rem] font-semibold hover:text-accent has-focus-visible:outline-2 has-focus-visible:outline-accent">
      <span className="sr-only">Sort by</span>
      <select value={value} onChange={(e) => onChange(e.target.value as T)} className="min-h-10 appearance-none bg-transparent pl-2 pr-7 text-right outline-none">
        {options.map(([v, label]) => (
          <option key={v} value={v}>
            {label}
          </option>
        ))}
      </select>
      <Icon name="down" className="pointer-events-none absolute right-1 size-4" />
    </label>
  )
}

interface FiltersProps {
  active: number // how many filters are set
  shown: number // how many jobs are left
  onClear: () => void
  children: ReactNode
}

/** The filters as a column beside the list on a wide screen. */
export function FilterColumn({ active, onClear, children }: FiltersProps) {
  return (
    <aside aria-label="Filters" className="sticky top-22 hidden max-h-[calc(100dvh-6rem)] self-start overflow-y-auto pb-4 pr-1 lg:block">
      <div className="space-y-6 px-2.5">
        {children}
        {active > 0 && (
          <button type="button" onClick={onClear} className="link">
            Clear filters
          </button>
        )}
      </div>
    </aside>
  )
}

/** The same filters behind a button that opens a sheet, on smaller screens. */
export function FilterButton({ active, shown, onClear, children }: FiltersProps) {
  const [open, setOpen] = useState(false)
  const sheet = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    if (!open) return
    sheet.current?.showModal()
    sheet.current?.focus() // the sheet itself, not its first button
  }, [open])
  const close = () => sheet.current?.close()

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className={`btn btn-secondary min-h-11 lg:hidden ${active ? 'border-accent text-accent' : ''}`}>
        <Icon name="filter" /> Filters{active > 0 && ` (${active})`}
      </button>
      {open && (
        <dialog ref={sheet} tabIndex={-1} aria-label="Filters" onClose={() => setOpen(false)} onClick={(e) => e.target === e.currentTarget && close()} className="sheet flex flex-col">
          <div className="flex items-center justify-between border-b border-line py-2 pl-5 pr-3">
            <h2 className="text-lg font-bold">Filters</h2>
            <button type="button" onClick={close} aria-label="Close" className="btn btn-quiet px-2">
              <Icon name="cross" />
            </button>
          </div>
          <div className="min-h-0 flex-1 space-y-6 overflow-y-auto px-5 py-5">{children}</div>
          <div className="flex gap-2 border-t border-line px-5 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3">
            <button type="button" onClick={onClear} disabled={!active} className="btn btn-secondary min-h-11 flex-1">
              Clear
            </button>
            <button type="button" onClick={close} className="btn btn-primary min-h-11 flex-[2]">
              Show {shown} job{shown === 1 ? '' : 's'}
            </button>
          </div>
        </dialog>
      )}
    </>
  )
}
