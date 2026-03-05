import { useQuery } from '@tanstack/react-query'
import { useParams, Link } from 'react-router-dom'
import { getEntity, getEntityGraph, getEntityTimeline } from '../lib/api'
import { ArrowLeft, GitBranch, Clock, AlertCircle } from 'lucide-react'
import clsx from 'clsx'

const NODE_COLORS = {
  customer: 'bg-green-100 text-green-700 border-green-300',
  product: 'bg-blue-100 text-blue-700 border-blue-300',
  order: 'bg-orange-100 text-orange-700 border-orange-300',
  channel: 'bg-purple-100 text-purple-700 border-purple-300',
  inventory: 'bg-cyan-100 text-cyan-700 border-cyan-300',
  employee: 'bg-pink-100 text-pink-700 border-pink-300',
}

function GraphVisualization({ graph }) {
  if (!graph || !graph.nodes?.length) return <p className="text-sm text-gray-400">No graph data</p>

  // Simple force-layout-like grid visualization
  const centerNode = graph.nodes[0]
  const otherNodes = graph.nodes.slice(1)

  return (
    <div className="relative min-h-[400px] flex items-center justify-center">
      {/* Center node */}
      <div className={clsx('absolute z-10 px-4 py-3 rounded-xl border-2 shadow-lg text-center max-w-[160px]', NODE_COLORS[centerNode.type])}>
        <p className="text-xs font-bold uppercase mb-1">{centerNode.type}</p>
        <p className="text-sm font-semibold truncate">{centerNode.label}</p>
      </div>

      {/* Surrounding nodes */}
      {otherNodes.map((node, i) => {
        const angle = (2 * Math.PI * i) / otherNodes.length - Math.PI / 2
        const radius = 160
        const x = Math.cos(angle) * radius
        const y = Math.sin(angle) * radius

        return (
          <div
            key={node.id}
            className={clsx('absolute px-3 py-2 rounded-lg border text-center max-w-[140px]', NODE_COLORS[node.type] || 'bg-gray-100 text-gray-700 border-gray-300')}
            style={{ transform: `translate(${x}px, ${y}px)` }}
          >
            <p className="text-[10px] font-bold uppercase">{node.type}</p>
            <p className="text-xs font-medium truncate">{node.label}</p>
          </div>
        )
      })}

      {/* Edges as SVG lines */}
      <svg className="absolute inset-0 w-full h-full pointer-events-none" style={{ zIndex: 0 }}>
        {graph.edges?.map((edge, i) => {
          const sourceIdx = graph.nodes.findIndex(n => n.id === edge.source)
          const targetIdx = graph.nodes.findIndex(n => n.id === edge.target)
          if (sourceIdx < 0 || targetIdx < 0) return null

          const getPos = (idx) => {
            if (idx === 0) return { x: 0, y: 0 }
            const angle = (2 * Math.PI * (idx - 1)) / otherNodes.length - Math.PI / 2
            return { x: Math.cos(angle) * 160, y: Math.sin(angle) * 160 }
          }

          const s = getPos(sourceIdx)
          const t = getPos(targetIdx)
          const cx = 50, cy = 50 // center percentage

          return (
            <line
              key={i}
              x1={`${cx}%`} y1={`${cy}%`}
              x2={`${cx}%`} y2={`${cy}%`}
              style={{
                transform: `translate(${s.x}px, ${s.y}px)`,
                x2: t.x, y2: t.y,
              }}
              stroke="#c4b5fd"
              strokeWidth="1.5"
              strokeDasharray="4 2"
            />
          )
        })}
      </svg>
    </div>
  )
}

function TimelineView({ timeline }) {
  if (!timeline?.length) return <p className="text-sm text-gray-400">No timeline data</p>

  const layerColor = {
    bronze: 'bg-amber-500',
    silver: 'bg-gray-400',
    gold: 'bg-yellow-500',
  }

  return (
    <div className="space-y-3">
      {timeline.map(entry => (
        <div key={entry.id} className="flex items-start gap-3">
          <div className={clsx('w-2.5 h-2.5 rounded-full mt-1.5 shrink-0', layerColor[entry.layer] || 'bg-gray-300')} />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-sm font-medium text-gray-800">{entry.operation}</span>
              <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">{entry.layer}</span>
              <span className="text-xs text-gray-400">{entry.source_system}</span>
            </div>
            <p className="text-xs text-gray-400 mt-0.5">{new Date(entry.timestamp).toLocaleString()}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

export default function EntityDetail() {
  const { type, id } = useParams()

  const { data: entity, isLoading } = useQuery({ queryKey: ['entity', type, id], queryFn: () => getEntity(type, id) })
  const { data: graph } = useQuery({ queryKey: ['graph', type, id], queryFn: () => getEntityGraph(type, id), enabled: type === 'customer' || type === 'product' })
  const { data: timeline } = useQuery({ queryKey: ['timeline', type, id], queryFn: () => getEntityTimeline(type, id) })

  if (isLoading) return <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" /></div>

  return (
    <div className="space-y-6">
      <Link to={`/entities/${type}`} className="inline-flex items-center gap-1 text-sm text-twin-600 hover:text-twin-800">
        <ArrowLeft size={16} /> Back to {type}s
      </Link>

      {/* Entity Header */}
      <div className="bg-white rounded-xl border p-6">
        <div className="flex items-center gap-3 mb-4">
          <span className={clsx('px-2.5 py-1 rounded-lg text-xs font-bold uppercase', NODE_COLORS[type])}>{type}</span>
          <h1 className="text-xl font-bold text-gray-900">{entity?.name || entity?.order_number || entity?.warehouse || id}</h1>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {entity && Object.entries(entity).filter(([k]) => !['id', 'created_at', 'updated_at'].includes(k)).map(([key, val]) => (
            <div key={key}>
              <p className="text-xs text-gray-400 uppercase">{key.replace(/_/g, ' ')}</p>
              <p className="text-sm text-gray-800 font-medium mt-0.5">{val === null ? '—' : String(val)}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Graph & Timeline */}
      <div className="grid lg:grid-cols-2 gap-6">
        {(type === 'customer' || type === 'product') && (
          <div className="bg-white rounded-xl border p-5">
            <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><GitBranch size={16} /> Knowledge Graph (1-2 Hops)</h3>
            <GraphVisualization graph={graph} />
          </div>
        )}
        <div className="bg-white rounded-xl border p-5">
          <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2"><Clock size={16} /> Data Lineage Timeline</h3>
          <div className="max-h-[400px] overflow-y-auto">
            <TimelineView timeline={timeline} />
          </div>
        </div>
      </div>
    </div>
  )
}
