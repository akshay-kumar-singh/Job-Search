import type { ReactNode } from 'react'
import Icon from './Icon'

/** A help page: questions that open to their answers, the first one already open. */
export default function Answers({ items }: { items: { question: string; answer: ReactNode }[] }) {
  return (
    <div className="card divide-y divide-line">
      {items.map(({ question, answer }, i) => (
        <details key={question} open={i === 0} className="group">
          <summary className="flex items-center gap-3 px-5 py-4 text-[1.0625rem] font-semibold hover:text-accent sm:px-6">
            <span className="flex-1">{question}</span>
            <Icon name="down" className="size-5 text-faint transition-transform group-open:rotate-180" />
          </summary>
          <div className="max-w-3xl space-y-3 px-5 pb-5 text-muted sm:px-6 [&_b]:font-semibold [&_b]:text-ink [&_li]:pl-1 [&_ul]:list-disc [&_ul]:space-y-1.5 [&_ul]:pl-5">{answer}</div>
        </details>
      ))}
    </div>
  )
}
