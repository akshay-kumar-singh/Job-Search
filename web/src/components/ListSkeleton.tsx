/** Grey placeholder cards shown while the jobs load. */
export default function ListSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-3" role="status" aria-label="Loading jobs">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="card animate-pulse p-4 sm:p-5">
          <div className="flex gap-4">
            <div className="hidden size-16 shrink-0 rounded-xl bg-sunken sm:block" />
            <div className="flex-1 space-y-3 pt-1">
              <div className="h-4 w-3/5 rounded bg-sunken" />
              <div className="h-3 w-2/5 rounded bg-sunken" />
              <div className="flex gap-2 pt-1">
                <div className="h-5 w-24 rounded bg-sunken" />
                <div className="h-5 w-32 rounded bg-sunken" />
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
