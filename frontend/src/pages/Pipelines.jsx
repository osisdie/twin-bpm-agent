import { useQuery } from '@tanstack/react-query'
import { getPipelines } from '../lib/api'
import { Activity, Play, CheckCircle2, XCircle, AlertCircle, Clock } from 'lucide-react'
import clsx from 'clsx'

const STATUS_CONFIG = {
  running: { icon: Play, color: 'text-blue-600 bg-blue-50 border-blue-200', dot: 'bg-blue-500 animate-pulse' },
  completed: { icon: CheckCircle2, color: 'text-green-600 bg-green-50 border-green-200', dot: 'bg-green-500' },
  failed: { icon: XCircle, color: 'text-red-600 bg-red-50 border-red-200', dot: 'bg-red-500' },
}

const TYPE_BADGE = {
  cdc: 'bg-emerald-100 text-emerald-700',
  batch: 'bg-amber-100 text-amber-700',
  resolution: 'bg-violet-100 text-violet-700',
}

export default function Pipelines() {
  const { data, isLoading, error } = useQuery({ queryKey: ['pipelines'], queryFn: () => getPipelines() })

  if (isLoading) return <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" /></div>
  if (error) return <div className="bg-red-50 text-red-700 p-4 rounded-lg flex items-center gap-2"><AlertCircle size={18} /> Error loading pipelines</div>

  const running = data?.filter(p => p.status === 'running') || []
  const completed = data?.filter(p => p.status === 'completed') || []
  const failed = data?.filter(p => p.status === 'failed') || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2"><Activity size={24} /> Pipeline Observability</h1>
        <p className="text-sm text-gray-500 mt-1">Real-time CDC + Batch + Entity Resolution — pipeline status and error tracking</p>
      </div>

      {/* Summary */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-blue-50 rounded-xl border border-blue-200 p-4 flex items-center gap-3">
          <Play size={22} className="text-blue-600" />
          <div>
            <p className="text-2xl font-bold text-blue-700">{running.length}</p>
            <p className="text-xs text-blue-500">Running</p>
          </div>
        </div>
        <div className="bg-green-50 rounded-xl border border-green-200 p-4 flex items-center gap-3">
          <CheckCircle2 size={22} className="text-green-600" />
          <div>
            <p className="text-2xl font-bold text-green-700">{completed.length}</p>
            <p className="text-xs text-green-500">Completed</p>
          </div>
        </div>
        <div className="bg-red-50 rounded-xl border border-red-200 p-4 flex items-center gap-3">
          <XCircle size={22} className="text-red-600" />
          <div>
            <p className="text-2xl font-bold text-red-700">{failed.length}</p>
            <p className="text-xs text-red-500">Failed</p>
          </div>
        </div>
      </div>

      {/* Pipeline List */}
      <div className="space-y-3">
        {data?.map(pipeline => {
          const cfg = STATUS_CONFIG[pipeline.status] || STATUS_CONFIG.completed
          const Icon = cfg.icon
          const duration = pipeline.finished_at
            ? Math.round((new Date(pipeline.finished_at) - new Date(pipeline.started_at)) / 60000)
            : null

          return (
            <div key={pipeline.id} className={clsx('bg-white rounded-xl border p-4', pipeline.status === 'failed' && 'border-red-200')}>
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div className="flex items-center gap-3">
                  <div className={clsx('w-2.5 h-2.5 rounded-full', cfg.dot)} />
                  <h4 className="font-semibold text-gray-800">{pipeline.pipeline_name}</h4>
                  <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', TYPE_BADGE[pipeline.pipeline_type])}>
                    {pipeline.pipeline_type}
                  </span>
                </div>
                <div className="flex items-center gap-4 text-sm text-gray-500">
                  <span className="flex items-center gap-1"><Clock size={14} /> {new Date(pipeline.started_at).toLocaleTimeString()}</span>
                  {duration !== null && <span>{duration} min</span>}
                  <span className={clsx('px-2 py-0.5 rounded-full text-xs font-medium border', cfg.color)}>
                    {pipeline.status}
                  </span>
                </div>
              </div>
              <div className="mt-2 flex items-center gap-6 text-xs text-gray-400">
                <span>Source: {pipeline.source_system}</span>
                <span>Processed: {pipeline.records_processed.toLocaleString()}</span>
                {pipeline.records_failed > 0 && <span className="text-red-500">Failed: {pipeline.records_failed}</span>}
              </div>
              {pipeline.error_message && (
                <p className="mt-2 text-xs text-red-600 bg-red-50 px-3 py-1.5 rounded">{pipeline.error_message}</p>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
