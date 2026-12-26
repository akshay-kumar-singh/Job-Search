import { useEffect } from 'react'

interface Props {
  text: string
  onUndo: () => void
  onClose: () => void
}

const SECONDS = 7

/** Says what just happened to a job that left the list, with a way back. Give it a key, so that each message gets its own time. */
export default function Toast({ text, onUndo, onClose }: Props) {
  useEffect(() => {
    const timer = window.setTimeout(onClose, SECONDS * 1000)
    return () => window.clearTimeout(timer)
  }, [onClose])
  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-20 z-30 flex justify-center px-4 lg:bottom-6">
      <div role="status" className="pointer-events-auto flex min-w-0 max-w-md items-center gap-3 rounded-xl bg-ink py-1.5 pl-4 pr-1.5 text-[0.9375rem] text-white shadow-lg">
        <span className="min-w-0 truncate">{text}</span>
        <button type="button" onClick={onUndo} className="btn shrink-0 bg-white/15 hover:bg-white/25">
          Undo
        </button>
      </div>
    </div>
  )
}
