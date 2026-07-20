import { Activity } from 'lucide-react'
import type { Indicator, StructureItem, TradeSignal } from '@/lib/trading-data'
import { cn } from '@/lib/utils'

interface AnalysisGridProps {
  signal: TradeSignal
}

const stateDot = {
  bull: 'bg-bull',
  bear: 'bg-bear',
  neutral: 'bg-muted-foreground',
} as const

const stateText = {
  bull: 'text-bull',
  bear: 'text-bear',
  neutral: 'text-muted-foreground',
} as const

function Row({ item }: { item: StructureItem | Indicator }) {
  return (
    <div className="flex flex-col gap-1 rounded-lg border border-border bg-muted/30 p-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted-foreground">
          {item.label}
        </span>
        <span className="flex items-center gap-1.5">
          <span
            className={cn('size-2 rounded-full', stateDot[item.state])}
            aria-hidden="true"
          />
          <span className={cn('text-sm font-semibold', stateText[item.state])}>
            {item.value}
          </span>
        </span>
      </div>
      <p className="text-xs leading-snug text-muted-foreground">
        {item.detail}
      </p>
    </div>
  )
}

export function AnalysisGrid({ signal }: AnalysisGridProps) {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <section
        aria-label="Market structure and smart money concepts"
        className="rounded-xl border border-border bg-card p-5"
      >
        <h3 className="mb-4 text-sm font-semibold">Market Structure &amp; SMC</h3>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {signal.structure.map((item) => (
            <Row key={item.label} item={item} />
          ))}
        </div>
      </section>

      <section
        aria-label="Technical indicators"
        className="rounded-xl border border-border bg-card p-5"
      >
        <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold">
          <Activity className="size-4 text-gold" aria-hidden="true" />
          Technical Indicators
        </h3>
        <div className="grid grid-cols-1 gap-2">
          {signal.indicators.map((item) => (
            <Row key={item.label} item={item} />
          ))}
        </div>
      </section>
    </div>
  )
}
