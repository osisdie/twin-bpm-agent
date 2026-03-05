import { useQuery } from '@tanstack/react-query'
import { getWorkflowRuns, getWorkflowStats } from '../lib/api'
import { useState } from 'react'
import {
  Workflow, GitBranch, CheckCircle2, AlertTriangle, Clock, Zap,
  Play, XCircle, AlertCircle, ChevronDown, ChevronUp
} from 'lucide-react'
import clsx from 'clsx'

const STATUS_CONFIG = {
  running: { icon: Play, color: 'text-blue-600 bg-blue-50 border-blue-200', dot: 'bg-blue-500 animate-pulse', label: 'Running' },
  completed: { icon: CheckCircle2, color: 'text-green-600 bg-green-50 border-green-200', dot: 'bg-green-500', label: 'Completed' },
  failed: { icon: XCircle, color: 'text-red-600 bg-red-50 border-red-200', dot: 'bg-red-500', label: 'Failed' },
  needs_review: { icon: AlertTriangle, color: 'text-amber-600 bg-amber-50 border-amber-200', dot: 'bg-amber-500', label: 'Needs Review' },
}

const NODE_LABELS = {
  retrieve_state: 'Retrieve State',
  analyze_quality: 'Analyze Quality',
  generate_actions: 'Generate Actions',
  apply_updates: 'Apply Updates',
  hitl_review: 'HITL Review',
}

const STEP_STATUS_COLOR = {
  completed: 'bg-green-500',
  failed: 'bg-red-500',
  skipped: 'bg-gray-400',
  running: 'bg-blue-500 animate-pulse',
}

// ── StateGraph Visualization ──
function WorkflowGraph({ steps = [] }) {
  const stepMap = {}
  for (const s of steps) {
    stepMap[s.node] = s.status
  }

  const nodes = [
    { id: 'retrieve_state', x: 60, y: 50 },
    { id: 'analyze_quality', x: 220, y: 50 },
    { id: 'generate_actions', x: 380, y: 50 },
    { id: 'apply_updates', x: 540, y: 50 },
    { id: 'hitl_review', x: 380, y: 130 },
  ]

  const edges = [
    { from: 'retrieve_state', to: 'analyze_quality', type: 'solid' },
    { from: 'analyze_quality', to: 'generate_actions', type: 'dashed', label: '0.5-0.8' },
    { from: 'analyze_quality', to: 'apply_updates', type: 'dashed', label: '≥0.8' },
    { from: 'analyze_quality', to: 'hitl_review', type: 'dashed', label: '<0.5' },
    { from: 'generate_actions', to: 'apply_updates', type: 'solid' },
  ]

  const nodeColor = (id) => {
    const status = stepMap[id]
    if (status === 'completed') return { fill: '#dcfce7', stroke: '#22c55e' }
    if (status === 'failed') return { fill: '#fef2f2', stroke: '#ef4444' }
    if (status === 'running') return { fill: '#dbeafe', stroke: '#3b82f6' }
    if (status === 'skipped') return { fill: '#f3f4f6', stroke: '#9ca3af' }
    return { fill: '#f9fafb', stroke: '#d1d5db' }
  }

  const nodePos = {}
  for (const n of nodes) nodePos[n.id] = n

  return (
    <svg viewBox="0 0 660 180" className="w-full max-w-3xl" style={{ minHeight: 160 }}>
      {/* Edges */}
      {edges.map((e, i) => {
        const from = nodePos[e.from]
        const to = nodePos[e.to]
        const x1 = from.x + 60
        const y1 = from.y + 16
        const x2 = to.x
        const y2 = to.y + 16
        return (
          <g key={i}>
            <line
              x1={x1} y1={y1} x2={x2} y2={y2}
              stroke="#9ca3af"
              strokeWidth={1.5}
              strokeDasharray={e.type === 'dashed' ? '5,4' : undefined}
              markerEnd="url(#arrowhead)"
            />
            {e.label && (
              <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 6} textAnchor="middle" fontSize={9} fill="#6b7280">{e.label}</text>
            )}
          </g>
        )
      })}

      {/* Arrowhead marker */}
      <defs>
        <marker id="arrowhead" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
          <polygon points="0 0, 8 3, 0 6" fill="#9ca3af" />
        </marker>
      </defs>

      {/* Nodes */}
      {nodes.map(n => {
        const { fill, stroke } = nodeColor(n.id)
        return (
          <g key={n.id}>
            <rect x={n.x} y={n.y} width={120} height={32} rx={8}
              fill={fill} stroke={stroke} strokeWidth={2} />
            <text x={n.x + 60} y={n.y + 20} textAnchor="middle" fontSize={10}
              fontWeight={600} fill="#374151">
              {NODE_LABELS[n.id]}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

// ── Expandable Run Card ──
function RunCard({ run }) {
  const [expanded, setExpanded] = useState(false)
  const cfg = STATUS_CONFIG[run.status] || STATUS_CONFIG.completed
  const Icon = cfg.icon

  const duration = run.finished_at
    ? Math.round((new Date(run.finished_at) - new Date(run.started_at)) / 1000)
    : null

  const stepsCompleted = (run.steps || []).filter(s => s.status === 'completed').length
  const stepsTotal = (run.steps || []).length

  return (
    <div className={clsx('bg-white rounded-xl border p-4 transition-shadow hover:shadow-sm',
      run.status === 'failed' && 'border-red-200',
      run.status === 'needs_review' && 'border-amber-200'
    )}>
      <div
        className="flex items-center justify-between flex-wrap gap-2 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          <div className={clsx('w-2.5 h-2.5 rounded-full', cfg.dot)} />
          <h4 className="font-semibold text-gray-800">{run.workflow_name}</h4>
          <span className="text-xs px-2 py-0.5 rounded-full font-medium bg-indigo-100 text-indigo-700">
            {run.entity_type}
          </span>
        </div>
        <div className="flex items-center gap-3 text-sm text-gray-500">
          <span className="flex items-center gap-1"><Clock size={14} /> {new Date(run.started_at).toLocaleTimeString()}</span>
          {duration !== null && <span>{duration}s</span>}
          {run.quality_score !== null && run.quality_score !== undefined && (
            <span className={clsx('text-xs font-medium',
              run.quality_score >= 0.8 ? 'text-green-600' : run.quality_score >= 0.5 ? 'text-amber-600' : 'text-red-600'
            )}>
              Q: {(run.quality_score * 100).toFixed(0)}%
            </span>
          )}
          <span className={clsx('px-2 py-0.5 rounded-full text-xs font-medium border', cfg.color)}>
            {cfg.label}
          </span>
          <span className="text-xs text-gray-400">
            Steps: {stepsCompleted}/{stepsTotal}
          </span>
          {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        </div>
      </div>

      <div className="mt-2 flex items-center gap-4 text-xs text-gray-400">
        <span>Entity: {run.entity_type}/{run.entity_id?.slice(0, 8)}...</span>
      </div>

      {run.error_message && (
        <p className="mt-2 text-xs text-red-600 bg-red-50 px-3 py-1.5 rounded">{run.error_message}</p>
      )}

      {/* Expanded: Step Timeline + Graph */}
      {expanded && (
        <div className="mt-4 space-y-4">
          {/* Mini graph for this run */}
          <div className="bg-gray-50 rounded-lg p-3">
            <p className="text-xs font-medium text-gray-500 mb-2">Workflow Graph</p>
            <WorkflowGraph steps={run.steps || []} />
          </div>

          {/* Step timeline */}
          <div className="space-y-2">
            <p className="text-xs font-medium text-gray-500">Execution Steps</p>
            {(run.steps || []).map((step, i) => (
              <div key={i} className="flex items-start gap-3 text-xs">
                <div className="flex flex-col items-center">
                  <div className={clsx('w-3 h-3 rounded-full mt-0.5', STEP_STATUS_COLOR[step.status] || 'bg-gray-300')} />
                  {i < (run.steps || []).length - 1 && <div className="w-0.5 h-6 bg-gray-200 mt-1" />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-gray-700">{NODE_LABELS[step.node] || step.node}</span>
                    <span className={clsx('px-1.5 py-0.5 rounded text-[10px] font-medium',
                      step.status === 'completed' ? 'bg-green-100 text-green-700' :
                      step.status === 'failed' ? 'bg-red-100 text-red-700' :
                      step.status === 'skipped' ? 'bg-gray-100 text-gray-500' :
                      'bg-blue-100 text-blue-700'
                    )}>
                      {step.status}
                    </span>
                  </div>
                  {step.detail && <p className="text-gray-500 mt-0.5">{step.detail}</p>}
                  <p className="text-gray-300 mt-0.5">{new Date(step.timestamp).toLocaleTimeString()}</p>
                </div>
              </div>
            ))}
          </div>

          {/* Actions if any */}
          {run.actions && Array.isArray(run.actions) && run.actions.length > 0 && (
            <div className="bg-indigo-50 rounded-lg p-3">
              <p className="text-xs font-medium text-indigo-600 mb-1">Generated Actions</p>
              {run.actions.map((a, i) => (
                <div key={i} className="flex items-center gap-2 text-xs text-indigo-700 mt-1">
                  <Zap size={12} />
                  <span>{a.action}</span>
                  <span className={clsx('px-1.5 py-0.5 rounded text-[10px] font-medium',
                    a.priority === 'critical' ? 'bg-red-100 text-red-700' :
                    a.priority === 'high' ? 'bg-amber-100 text-amber-700' :
                    'bg-blue-100 text-blue-700'
                  )}>{a.priority}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}


export default function AgentWorkflow() {
  const { data: runs, isLoading: runsLoading, error: runsError } = useQuery({
    queryKey: ['workflow-runs'],
    queryFn: getWorkflowRuns,
    refetchInterval: 15000,
  })
  const { data: stats } = useQuery({
    queryKey: ['workflow-stats'],
    queryFn: getWorkflowStats,
    refetchInterval: 15000,
  })

  if (runsLoading) return (
    <div className="flex justify-center py-12">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" />
    </div>
  )
  if (runsError) return (
    <div className="bg-red-50 text-red-700 p-4 rounded-lg flex items-center gap-2">
      <AlertCircle size={18} /> Error loading workflow data
    </div>
  )

  const latestRun = runs?.[0]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Workflow size={24} /> Agent Workflow Monitoring
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          LangGraph StateGraph execution — retrieve, analyze, generate actions, apply updates, HITL review
        </p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-blue-50 rounded-xl border border-blue-200 p-4 flex items-center gap-3">
          <Play size={22} className="text-blue-600" />
          <div>
            <p className="text-2xl font-bold text-blue-700">{stats?.running || 0}</p>
            <p className="text-xs text-blue-500">Running</p>
          </div>
        </div>
        <div className="bg-green-50 rounded-xl border border-green-200 p-4 flex items-center gap-3">
          <CheckCircle2 size={22} className="text-green-600" />
          <div>
            <p className="text-2xl font-bold text-green-700">{stats?.completed || 0}</p>
            <p className="text-xs text-green-500">Completed</p>
          </div>
        </div>
        <div className="bg-red-50 rounded-xl border border-red-200 p-4 flex items-center gap-3">
          <XCircle size={22} className="text-red-600" />
          <div>
            <p className="text-2xl font-bold text-red-700">{stats?.failed || 0}</p>
            <p className="text-xs text-red-500">Failed</p>
          </div>
        </div>
        <div className="bg-amber-50 rounded-xl border border-amber-200 p-4 flex items-center gap-3">
          <AlertTriangle size={22} className="text-amber-600" />
          <div>
            <p className="text-2xl font-bold text-amber-700">{stats?.needs_review || 0}</p>
            <p className="text-xs text-amber-500">Needs Review</p>
          </div>
        </div>
      </div>

      {/* StateGraph Visualization (latest run) */}
      <div className="bg-white rounded-xl border p-5">
        <h3 className="text-sm font-semibold text-gray-700 flex items-center gap-2 mb-3">
          <GitBranch size={16} /> StateGraph — Latest Execution
        </h3>
        <WorkflowGraph steps={latestRun?.steps || []} />
        <div className="flex gap-4 mt-3 text-xs text-gray-400">
          <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-green-200 border border-green-500 inline-block" /> Completed</span>
          <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-blue-200 border border-blue-500 inline-block" /> Running</span>
          <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-gray-100 border border-gray-400 inline-block" /> Pending</span>
          <span className="flex items-center gap-1 border-l pl-4 border-gray-200"><span className="border-b border-dashed border-gray-400 w-5 inline-block" /> Conditional</span>
        </div>
      </div>

      {/* Run History */}
      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-gray-700">
          Run History ({runs?.length || 0} runs)
        </h3>
        {runs?.length === 0 && (
          <div className="bg-gray-50 rounded-xl border p-8 text-center text-gray-400">
            <Workflow size={32} className="mx-auto mb-2 opacity-50" />
            <p>No workflow runs yet. The agent will start executing workflows shortly.</p>
          </div>
        )}
        {runs?.map(run => <RunCard key={run.id} run={run} />)}
      </div>
    </div>
  )
}
