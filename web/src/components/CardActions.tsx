import type { ReactNode } from 'react'
import type { Application, Status } from '../types'
import { STATUSES } from '../types'
import { shortDate } from '../lib/format'
import Icon from './Icon'

export interface Tracking {
  tracked?: Application
  opened: boolean // the apply page was opened from here a moment ago
  onTrack: (status: Status) => void
  onStatus: (status: Status) => void
  onUntrack: () => void
  onNotYet: () => void
}
interface Props extends Tracking {
  links: ReactNode // apply, notification
  site: string // where the apply link leads, for "Did you apply on …?"
  expanded: boolean
  onExpand: () => void
}

/** The bottom of every job card: apply, keep track of it, hide it, or see more. */
export default function CardActions({ tracked, opened, onTrack, onStatus, onUntrack, onNotYet, links, site, expanded, onExpand }: Props) {
  return (
    <div className="mt-4">
      {opened && !tracked && (
        <div className="mb-3 flex flex-wrap items-center gap-2 rounded-lg bg-accent-soft py-2 pl-3.5 pr-2 text-[0.9375rem]">
          <span className="mr-auto font-semibold">Did you apply on {site}?</span>
          <button type="button" onClick={() => onTrack('Applied')} className="btn btn-primary">
            Yes, I applied
          </button>
          <button type="button" onClick={onNotYet} className="btn btn-quiet">
            Not yet
          </button>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <div className="flex flex-wrap gap-2 max-sm:w-full max-sm:*:flex-1">{links}</div>
        {tracked ? (
          <>
            <select value={tracked.status} onChange={(e) => onStatus(e.target.value as Status)} aria-label="Status" className="field min-h-10 w-auto text-[0.9375rem]">
              {STATUSES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <span className="text-sm text-muted">{shortDate(tracked.appliedOn)}</span>
            <button type="button" onClick={onUntrack} className="btn btn-quiet">
              Undo
            </button>
          </>
        ) : (
          <>
            <button type="button" onClick={() => onTrack('Applied')} className="btn btn-secondary">
              <Icon name="check" className="size-4" /> Mark applied
            </button>
            <button type="button" onClick={() => onTrack('Not interested')} title="Not interested: hide this job" className="btn btn-quiet">
              Hide
            </button>
          </>
        )}
        <button type="button" onClick={onExpand} aria-expanded={expanded} className="btn btn-quiet -mr-2.5 ml-auto">
          {expanded ? 'Less' : 'Details'} <Icon name="down" className={`size-4 transition-transform ${expanded ? 'rotate-180' : ''}`} />
        </button>
      </div>
    </div>
  )
}
