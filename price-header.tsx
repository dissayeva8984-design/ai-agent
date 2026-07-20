import { ArrowDownRight, ArrowUpRight, Clock, Coins } from 'lucide-react'
import type { TradeSignal } from '@/lib/trading-data'
import { cn } from '@/lib/utils'

interface PriceHeaderProps {
  signal: TradeSignal
}

export function PriceHeader({ signal }: PriceHeaderProps) {
  const positive = signal.priceChange >= 0
  const updated = new Date(signal.updatedAt).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5 md:flex-row md:items-center md:justify-between">
      <div className="flex items-center gap-4">
        <div className="flex size-12 items-center justify-center rounded-lg bg-gold/15 text-gold">
          <Coins className="size-6" aria-hidden="true" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold tracking-tight">
              {signal.symbol}
            </h2>
            <span className="rounded-md bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground">
              Gold Spot
            </span>
          </div>
          <p className="text-sm text-muted-foreground">
            AI Trading Analyst · Live setup
          </p>
        </div>
      </div>

      <div className="flex items-end gap-6">
        <div className="text-right">
          <p className="font-mono text-3xl font-semibold tabular-nums tracking-tight">
            ${signal.price.toFixed(2)}
          </p>
          <div
            className={cn(
              'mt-1 flex items-center justify-end gap-1 text-sm font-medium tabular-nums',
              positive ? 'text-bull' : 'text-bear',
            )}
          >
            {positive ? (
              <ArrowUpRight className="size-4" aria-hidden="true" />
            ) : (
              <ArrowDownRight className="size-4" aria-hidden="true" />
            )}
            <span>
              {positive ? '+' : ''}
              {signal.priceChange.toFixed(2)} ({positive ? '+' : ''}
              {signal.priceChangePct.toFixed(2)}%)
            </span>
          </div>
        </div>
        <div className="hidden items-center gap-1.5 text-xs text-muted-foreground sm:flex">
          <Clock className="size-3.5" aria-hidden="true" />
          <span className="tabular-nums">{updated}</span>
        </div>
      </div>
    </div>
  )
}
