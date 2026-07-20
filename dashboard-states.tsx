import { Inbox, RefreshCw, TriangleAlert } from 'lucide-react'
import { Button } from '@/components/ui/button'

function SkeletonBlock({ className }: { className?: string }) {
  return (
    <div
      className={`animate-pulse rounded-xl border border-border bg-card ${className ?? ''}`}
    />
  )
}

export function LoadingState() {
  return (
    <div className="flex flex-col gap-4" aria-busy="true" aria-label="Loading analysis">
      <SkeletonBlock className="h-24" />
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <SkeletonBlock className="h-52" />
        <SkeletonBlock className="h-52" />
      </div>
      <SkeletonBlock className="h-40" />
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <SkeletonBlock className="h-48" />
        <SkeletonBlock className="h-48" />
      </div>
    </div>
  )
}

function StateShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-[50vh] items-center justify-center rounded-xl border border-border bg-card p-8">
      <div className="flex max-w-sm flex-col items-center text-center">
        {children}
      </div>
    </div>
  )
}

export function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <StateShell>
      <div className="mb-4 flex size-14 items-center justify-center rounded-full bg-bear/15 text-bear">
        <TriangleAlert className="size-7" aria-hidden="true" />
      </div>
      <h3 className="text-lg font-semibold">Analysis unavailable</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        We could not load the latest XAUUSD analysis. The engine may be
        offline or waiting on market data.
      </p>
      <Button onClick={onRetry} className="mt-5 gap-2">
        <RefreshCw className="size-4" aria-hidden="true" />
        Retry
      </Button>
    </StateShell>
  )
}

export function EmptyState({ onRefresh }: { onRefresh: () => void }) {
  return (
    <StateShell>
      <div className="mb-4 flex size-14 items-center justify-center rounded-full bg-muted text-muted-foreground">
        <Inbox className="size-7" aria-hidden="true" />
      </div>
      <h3 className="text-lg font-semibold">No active setup</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        There is currently no valid trade setup for XAUUSD. The AI analyst is
        waiting for a higher-probability opportunity.
      </p>
      <Button
        onClick={onRefresh}
        variant="secondary"
        className="mt-5 gap-2"
      >
        <RefreshCw className="size-4" aria-hidden="true" />
        Check again
      </Button>
    </StateShell>
  )
}
