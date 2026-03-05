import { useQuery } from '@tanstack/react-query'
import { getQualityReport } from '../lib/api'
import { ShieldCheck, AlertTriangle, CheckCircle2, AlertCircle } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import clsx from 'clsx'

function ScoreBadge({ score }) {
  const color = score >= 95 ? 'text-green-600 bg-green-50' : score >= 85 ? 'text-yellow-600 bg-yellow-50' : 'text-red-600 bg-red-50'
  return <span className={clsx('px-2 py-0.5 rounded text-sm font-semibold', color)}>{score.toFixed(1)}%</span>
}

export default function DataQuality() {
  const { data, isLoading, error } = useQuery({ queryKey: ['quality'], queryFn: getQualityReport })

  if (isLoading) return <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" /></div>
  if (error) return <div className="bg-red-50 text-red-700 p-4 rounded-lg flex items-center gap-2"><AlertCircle size={18} /> Error loading quality data</div>

  // Get latest report per entity type
  const reports = data?.reports ?? data ?? []
  const quarantineCount = data?.quarantine_count ?? 0
  const latest = {}
  reports.forEach(r => {
    if (!latest[r.entity_type] || new Date(r.checked_at) > new Date(latest[r.entity_type].checked_at)) {
      latest[r.entity_type] = r
    }
  })
  const latestReports = Object.values(latest)

  const chartData = latestReports.map(r => ({
    entity: r.entity_type,
    Completeness: r.completeness_score,
    Accuracy: r.accuracy_score,
    Freshness: r.freshness_score,
  }))

  const overallScore = latestReports.length
    ? (latestReports.reduce((sum, r) => sum + (r.completeness_score + r.accuracy_score + r.freshness_score) / 3, 0) / latestReports.length).toFixed(1)
    : 0

  const totalIssues = latestReports.reduce((sum, r) => sum + r.invalid_records, 0)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2"><ShieldCheck size={24} /> Data Quality Gates</h1>
        <p className="text-sm text-gray-500 mt-1">Governance gates: Schema validation, completeness, anomaly detection — Bronze → Silver promotion</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border p-5 text-center">
          <CheckCircle2 size={28} className="mx-auto text-green-500 mb-2" />
          <p className="text-3xl font-bold text-gray-900">{overallScore}%</p>
          <p className="text-xs text-gray-500 mt-1">Overall Quality Score</p>
        </div>
        <div className="bg-white rounded-xl border p-5 text-center">
          <ShieldCheck size={28} className="mx-auto text-twin-500 mb-2" />
          <p className="text-3xl font-bold text-gray-900">{latestReports.length}</p>
          <p className="text-xs text-gray-500 mt-1">Entity Types Monitored</p>
        </div>
        <div className="bg-white rounded-xl border p-5 text-center">
          <AlertTriangle size={28} className="mx-auto text-amber-500 mb-2" />
          <p className="text-3xl font-bold text-gray-900">{quarantineCount || totalIssues}</p>
          <p className="text-xs text-gray-500 mt-1">Quarantined Records</p>
        </div>
      </div>

      {/* Quality Chart */}
      <div className="bg-white rounded-xl border p-5">
        <h3 className="font-semibold text-gray-800 mb-4">Quality Scores by Entity Type</h3>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={chartData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12 }} />
            <YAxis dataKey="entity" type="category" tick={{ fontSize: 12 }} width={80} />
            <Tooltip />
            <Legend iconSize={10} wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="Completeness" fill="#6366f1" radius={[0, 4, 4, 0]} />
            <Bar dataKey="Accuracy" fill="#10b981" radius={[0, 4, 4, 0]} />
            <Bar dataKey="Freshness" fill="#f59e0b" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Detailed Table */}
      <div className="bg-white rounded-xl border overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b bg-gray-50">
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Entity Type</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Total</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Valid</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Invalid</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Completeness</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Accuracy</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Freshness</th>
              <th className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">Checked</th>
            </tr>
          </thead>
          <tbody>
            {latestReports.map(r => (
              <tr key={r.id} className="border-b last:border-0 hover:bg-gray-50">
                <td className="py-3 px-4 text-sm font-medium capitalize">{r.entity_type}</td>
                <td className="py-3 px-4 text-sm">{r.total_records}</td>
                <td className="py-3 px-4 text-sm text-green-600">{r.valid_records}</td>
                <td className="py-3 px-4 text-sm text-red-600">{r.invalid_records}</td>
                <td className="py-3 px-4"><ScoreBadge score={r.completeness_score} /></td>
                <td className="py-3 px-4"><ScoreBadge score={r.accuracy_score} /></td>
                <td className="py-3 px-4"><ScoreBadge score={r.freshness_score} /></td>
                <td className="py-3 px-4 text-sm text-gray-400">{new Date(r.checked_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
