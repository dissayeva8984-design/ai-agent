import { Minus, TrendingDown, TrendingUp } from 'lucide-react'
import type { TradeSignal, TrendState } from '@/lib/trading-data'
import { cn } from '@/lib/utils'

interface TimeframeAnalysisProps {
  signal: TradeSignal
}

const trendConfig: Record<
  TrendState,
  { color: string; badge: string; icon: typeof TrendingUp }
> = {
  BULLISH: {
    color: 'text-bull',
    badge: 'bg-bull/15 text-bull',
    icon: TrendingUp,
  },
  BEARISH: {
    color: 'text-bear',
    badge: 'bg-bear/15 text-bear',
    icon: TrendingDown,
  },
  RANGING: {
    color: 'text-muted-foreground',
    badge: 'bg-muted text-muted-foreground',
    icon: Minus,
  },
}

export function TimeframeAnalysis({ signal }: TimeframeAnalysisProps) {
  return (
    <section
      aria-label="Multi-timeframe analysis"
      className="rounded-xl border border-border bg-card p-5"
    >
      <h3 className="mb-4 text-sm font-semibold">Multi-Timeframe Analysis</h3>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
        {signal.timeframes.map((tf) => {
          const cfg = trendConfig[tf.trend]
          const Icon = cfg.icon
          return (
            <div
              key={tf.timeframe}
              className="flex flex-col gap-2 rounded-lg border border-border bg-muted/30 p-3"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm font-bold">
                  {tf.timeframe}
                </span>
                <Icon className={cn('size-4', cfg.color)} aria-hidden="true" />
              </div>
              <span
                className={cn(
                  'w-fit rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide',
                  cfg.badge,
                )}
              >
                {tf.trend}
              </span>
              <p className="font-mono text-xs font-medium text-foreground">
                {tf.structure}
              </p>
              <p className="text-xs leading-snug text-muted-foreground">
                {tf.note}
              </p>
            </div>
          )
        })}
      </div>
    </section>
  )
}
