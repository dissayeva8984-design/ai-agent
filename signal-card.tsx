import { Minus, TrendingDown, TrendingUp } from 'lucide-react'
import type { TradeSignal } from '@/lib/trading-data'
import { cn } from '@/lib/utils'

interface SignalCardProps {
  signal: TradeSignal
}

const directionStyles = {
  BUY: {
    box: 'bg-bull/15 text-bull border-bull/30',
    icon: TrendingUp,
  },
  SELL: {
    box: 'bg-bear/15 text-bear border-bear/30',
    icon: TrendingDown,
  },
  'NO TRADE': {
    box: 'bg-muted text-muted-foreground border-border',
    icon: Minus,
  },
} as const

const biasColor = {
  BULLISH: 'text-bull',
  BEARISH: 'text-bear',
  NEUTRAL: 'text-muted-foreground',
} as const

export function SignalCard({ signal }: SignalCardProps) {
  const dir = directionStyles[signal.direction]
  const DirIcon = dir.icon

  return (
    <section
      aria-label="Trade signal"
      className="flex flex-col gap-5 rounded-xl border border-border bg-card p-5"
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Signal
          </p>
          <div
            className={cn(
              'mt-2 inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xl font-bold tracking-tight',
              dir.box,
            )}
          >
            <DirIcon className="size-5" aria-hidden="true" />
            {signal.direction}
          </div>
        </div>
        <div className="text-right">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Market Bias
          </p>
          <p
            className={cn(
              'mt-2 text-lg font-semibold',
              biasColor[signal.bias],
            )}
          >
            {signal.bias}
          </p>
          <p className="text-xs text-muted-foreground">{signal.quality}</p>
        </div>
      </div>

      <div>
        <div className="mb-1.5 flex items-center justify-between text-sm">
          <span className="font-medium text-muted-foreground">
            Confidence Score
          </span>
          <span className="font-mono font-semibold tabular-nums text-gold">
            {signal.confidence}%
          </span>
        </div>
        <div
          className="h-2 w-full overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-valuenow={signal.confidence}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className="h-full rounded-full bg-gold transition-all"
            style={{ width: `${signal.confidence}%` }}
          />
        </div>
      </div>

      <p className="text-sm leading-relaxed text-muted-foreground">
        {signal.summary}
      </p>
    </section>
  )
}
