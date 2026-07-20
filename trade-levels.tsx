import { ShieldAlert, Target } from 'lucide-react'
import type { TradeSignal } from '@/lib/trading-data'
import { cn } from '@/lib/utils'

interface TradeLevelsProps {
  signal: TradeSignal
}

function LevelRow({
  label,
  value,
  tone = 'default',
}: {
  label: string
  value: string
  tone?: 'default' | 'bull' | 'bear' | 'gold'
}) {
  const toneClass = {
    default: 'text-foreground',
    bull: 'text-bull',
    bear: 'text-bear',
    gold: 'text-gold',
  }[tone]

  return (
    <div className="flex items-center justify-between border-b border-border py-2.5 last:border-b-0">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className={cn('font-mono text-sm font-semibold tabular-nums', toneClass)}>
        {value}
      </span>
    </div>
  )
}

export function TradeLevels({ signal }: TradeLevelsProps) {
  return (
    <section
      aria-label="Trade levels"
      className="flex flex-col gap-4 rounded-xl border border-border bg-card p-5"
    >
      <div className="flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold">
          <Target className="size-4 text-gold" aria-hidden="true" />
          Trade Levels
        </h3>
        <span className="flex items-center gap-1.5 rounded-md bg-gold/15 px-2 py-1 text-xs font-semibold text-gold">
          R:R 1:{signal.riskReward.toFixed(1)}
        </span>
      </div>

      <div className="rounded-lg bg-muted/40 px-4">
        <LevelRow
          label="Entry Zone"
          value={`${signal.entryLow.toFixed(2)} - ${signal.entryHigh.toFixed(2)}`}
          tone="gold"
        />
        <LevelRow
          label="Stop Loss"
          value={signal.stopLoss.toFixed(2)}
          tone="bear"
        />
        <LevelRow
          label="Take Profit 1"
          value={signal.takeProfit1.toFixed(2)}
          tone="bull"
        />
        <LevelRow
          label="Take Profit 2"
          value={signal.takeProfit2.toFixed(2)}
          tone="bull"
        />
      </div>

      <div className="flex items-start gap-2 rounded-lg border border-bear/25 bg-bear/10 p-3">
        <ShieldAlert
          className="mt-0.5 size-4 shrink-0 text-bear"
          aria-hidden="true"
        />
        <p className="text-xs leading-relaxed text-muted-foreground">
          <span className="font-semibold text-foreground">Invalidation: </span>
          {signal.invalidation}
        </p>
      </div>
    </section>
  )
}
