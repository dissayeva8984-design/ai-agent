'use client'

import { useCallback, useEffect, useState } from 'react'
import { Gauge, RefreshCw } from 'lucide-react'
import {
  fetchSignal,
  type LoadOutcome,
  type TradeSignal,
} from '@/lib/trading-data'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
import { PriceHeader } from './price-header'
import { SignalCard } from './signal-card'
import { TradeLevels } from './trade-levels'
import { TimeframeAnalysis } from './timeframe-analysis'
import { AnalysisGrid } from './analysis-grid'
import { EmptyState, ErrorState, LoadingState } from './dashboard-states'

type Status = 'loading' | 'success' | 'error' | 'empty'

const demoModes: { key: LoadOutcome; label: string }[] = [
  { key: 'success', label: 'Live Setup' },
  { key: 'empty', label: 'No Trade' },
  { key: 'error', label: 'Error' },
]

export function Dashboard() {
  const [status, setStatus] = useState<Status>('loading')
  const [signal, setSignal] = useState<TradeSignal | null>(null)
  const [mode, setMode] = useState<LoadOutcome>('success')

  const load = useCallback(async (outcome: LoadOutcome) => {
    setStatus('loading')
    try {
      const data = await fetchSignal(outcome)
      if (data) {
        setSignal(data)
        setStatus('success')
      } else {
        setSignal(null)
        setStatus('empty')
      }
    } catch {
      setSignal(null)
      setStatus('error')
    }
  }, [])

  useEffect(() => {
    load(mode)
  }, [mode, load])

  return (
    <main className="mx-auto flex max-w-5xl flex-col gap-4 px-4 py-6 md:py-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className="flex size-10 items-center justify-center rounded-lg bg-gold/15 text-gold">
            <Gauge className="size-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-balance text-xl font-bold tracking-tight">
              AI Gold Trading Analyst
            </h1>
            <p className="text-sm text-muted-foreground">
              XAUUSD · Smart Money Concepts · Demo data
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div
            className="flex rounded-lg border border-border bg-card p-1"
            role="group"
            aria-label="Demo state"
          >
            {demoModes.map((m) => (
              <button
                key={m.key}
                type="button"
                onClick={() => setMode(m.key)}
                className={cn(
                  'rounded-md px-3 py-1.5 text-xs font-medium transition-colors',
                  mode === m.key
                    ? 'bg-gold text-gold-foreground'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {m.label}
              </button>
            ))}
          </div>
          <Button
            variant="secondary"
            size="icon"
            onClick={() => load(mode)}
            aria-label="Refresh analysis"
          >
            <RefreshCw
              className={cn('size-4', status === 'loading' && 'animate-spin')}
              aria-hidden="true"
            />
          </Button>
        </div>
      </header>

      {status === 'loading' && <LoadingState />}
      {status === 'error' && <ErrorState onRetry={() => load(mode)} />}
      {status === 'empty' && <EmptyState onRefresh={() => load(mode)} />}
      {status === 'success' && signal && (
        <div className="flex flex-col gap-4">
          <PriceHeader signal={signal} />
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <SignalCard signal={signal} />
            <TradeLevels signal={signal} />
          </div>
          <TimeframeAnalysis signal={signal} />
          <AnalysisGrid signal={signal} />
        </div>
      )}

      <footer className="mt-2 text-center text-xs text-muted-foreground">
        Analysis / paper-trading only. Not financial advice. TradingView + AI
        integration coming in the next stage.
      </footer>
    </main>
  )
}
