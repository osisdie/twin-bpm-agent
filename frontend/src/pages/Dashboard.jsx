import { useQuery } from '@tanstack/react-query'
import { getDashboardStats } from '../lib/api'
import {
  Package, Users, ShoppingCart, Store, UserCheck, Warehouse,
  DollarSign, ShieldCheck, Activity, AlertCircle
} from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, Legend,
  PieChart, Pie, Cell
} from 'recharts'
import clsx from 'clsx'

const COLORS = ['#6366f1', '#8b5cf6', '#a78bfa', '#c4b5fd', '#818cf8', '#4f46e5']

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="bg-white rounded-xl border p-4 flex items-center gap-4">
      <div className={clsx('w-11 h-11 rounded-lg flex items-center justify-center', color)}>
        <Icon size={20} className="text-white" />
      </div>
      <div>
        <p className="text-2xl font-bold text-gray-900">{typeof value === 'number' ? value.toLocaleString() : value}</p>
        <p className="text-xs text-gray-500 mt-0.5">{label}</p>
      </div>
    </div>
  )
}

function PipelineRow({ run }) {
  const statusColor = {
    running: 'bg-blue-100 text-blue-700',
    completed: 'bg-green-100 text-green-700',
    failed: 'bg-red-100 text-red-700',
  }
  return (
    <tr className="border-b last:border-0 hover:bg-gray-50">
      <td className="py-2.5 px-3 text-sm font-medium">{run.pipeline_name}</td>
      <td className="py-2.5 px-3">
        <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', statusColor[run.status])}>
          {run.status}
        </span>
      </td>
      <td className="py-2.5 px-3 text-sm text-gray-500">{run.records_processed.toLocaleString()}</td>
      <td className="py-2.5 px-3 text-sm text-gray-500">{new Date(run.started_at).toLocaleTimeString()}</td>
    </tr>
  )
}

export default function Dashboard() {
  const { data, isLoading, error } = useQuery({ queryKey: ['dashboard'], queryFn: getDashboardStats })

  if (isLoading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" /></div>
  if (error) return <div className="bg-red-50 text-red-700 p-4 rounded-lg flex items-center gap-2"><AlertCircle size={18} /> Failed to load dashboard</div>

  const qualityRadar = data.quality_by_entity?.map(q => ({
    entity: q.entity_type,
    completeness: q.completeness_score,
    accuracy: q.accuracy_score,
    freshness: q.freshness_score,
  })) || []

  const entityDistribution = [
    { name: 'Products', value: data.total_products },
    { name: 'Customers', value: data.total_customers },
    { name: 'Orders', value: data.total_orders },
    { name: 'Channels', value: data.total_channels },
    { name: 'Employees', value: data.total_employees },
    { name: 'Inventory', value: data.total_inventory_items },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Governance Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">TwinBPM Platform — Gold Layer Entity Status & Pipeline Health</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
        <StatCard icon={Package} label="Products" value={data.total_products} color="bg-blue-500" />
        <StatCard icon={Users} label="Customers" value={data.total_customers} color="bg-green-500" />
        <StatCard icon={ShoppingCart} label="Orders" value={data.total_orders} color="bg-orange-500" />
        <StatCard icon={Store} label="Channels" value={data.total_channels} color="bg-purple-500" />
        <StatCard icon={UserCheck} label="Employees" value={data.total_employees} color="bg-pink-500" />
        <StatCard icon={Warehouse} label="Inventory Items" value={data.total_inventory_items} color="bg-cyan-500" />
        <StatCard icon={DollarSign} label="Total Revenue" value={`$${(data.total_revenue / 1000).toFixed(0)}K`} color="bg-emerald-500" />
        <StatCard icon={ShieldCheck} label="Avg Quality Score" value={`${data.avg_quality_score}%`} color="bg-twin-500" />
      </div>

      {/* Charts Row */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* Entity Distribution */}
        <div className="bg-white rounded-xl border p-5">
          <h3 className="font-semibold text-gray-800 mb-4">Entity Distribution (Gold Layer)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={entityDistribution}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Data Quality Radar */}
        <div className="bg-white rounded-xl border p-5">
          <h3 className="font-semibold text-gray-800 mb-4">Data Quality Scores by Entity</h3>
          {qualityRadar.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <RadarChart data={qualityRadar}>
                <PolarGrid />
                <PolarAngleAxis dataKey="entity" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Radar name="Completeness" dataKey="completeness" stroke="#6366f1" fill="#6366f1" fillOpacity={0.2} />
                <Radar name="Accuracy" dataKey="accuracy" stroke="#10b981" fill="#10b981" fillOpacity={0.2} />
                <Radar name="Freshness" dataKey="freshness" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.2} />
                <Legend iconSize={8} wrapperStyle={{ fontSize: 11 }} />
              </RadarChart>
            </ResponsiveContainer>
          ) : <p className="text-sm text-gray-400">No quality data yet</p>}
        </div>
      </div>

      {/* Pipeline Runs & Entity Pie */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl border p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-800">Recent Pipeline Runs</h3>
            <span className="flex items-center gap-1.5 text-xs px-2 py-1 rounded-full bg-blue-50 text-blue-700">
              <Activity size={12} /> {data.active_pipelines} active
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b text-xs text-gray-500 uppercase">
                  <th className="py-2 px-3">Pipeline</th>
                  <th className="py-2 px-3">Status</th>
                  <th className="py-2 px-3">Records</th>
                  <th className="py-2 px-3">Started</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_pipeline_runs?.map(run => <PipelineRow key={run.id} run={run} />)}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white rounded-xl border p-5">
          <h3 className="font-semibold text-gray-800 mb-4">Entity Mix</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={entityDistribution} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`} labelLine={false}>
                {entityDistribution.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  )
}
