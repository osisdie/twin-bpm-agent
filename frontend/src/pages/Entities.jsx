import { useQuery } from '@tanstack/react-query'
import { useParams, useNavigate, NavLink } from 'react-router-dom'
import { useState } from 'react'
import { getEntities } from '../lib/api'
import {
  Package, Users, ShoppingCart, Store, UserCheck, Warehouse,
  ChevronLeft, ChevronRight, Search, AlertCircle
} from 'lucide-react'
import clsx from 'clsx'

const ENTITY_TABS = [
  { type: 'customer', label: 'Customers', icon: Users },
  { type: 'product', label: 'Products', icon: Package },
  { type: 'order', label: 'Orders', icon: ShoppingCart },
  { type: 'channel', label: 'Channels', icon: Store },
  { type: 'employee', label: 'Employees', icon: UserCheck },
  { type: 'inventory', label: 'Inventory', icon: Warehouse },
]

const COLUMNS = {
  customer: ['name', 'account_id', 'segment', 'region', 'country', 'industry', 'ltv', 'source_system'],
  product: ['name', 'sku', 'category', 'subcategory', 'price', 'status', 'source_system'],
  order: ['order_number', 'total_amount', 'currency', 'order_status', 'source_system', 'ordered_at'],
  channel: ['name', 'code', 'channel_type', 'region', 'status', 'source_system'],
  employee: ['name', 'employee_id', 'department', 'role', 'team', 'source_system'],
  inventory: ['warehouse', 'region', 'quantity_on_hand', 'quantity_in_transit', 'reorder_point'],
}

function formatValue(key, val) {
  if (val === null || val === undefined) return '—'
  if (key === 'ltv' || key === 'price' || key === 'total_amount') return `$${Number(val).toLocaleString()}`
  if (key === 'ordered_at') return new Date(val).toLocaleDateString()
  return String(val)
}

export default function Entities() {
  const { type } = useParams()
  const navigate = useNavigate()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')

  const { data, isLoading, error } = useQuery({
    queryKey: ['entities', type, page, search],
    queryFn: () => getEntities(type, page, 20, search),
  })

  const columns = COLUMNS[type] || []

  return (
    <div className="space-y-4">
      {/* Entity Type Tabs */}
      <div className="flex gap-1 overflow-x-auto pb-2">
        {ENTITY_TABS.map(({ type: t, label, icon: Icon }) => (
          <NavLink
            key={t}
            to={`/entities/${t}`}
            onClick={() => { setPage(1); setSearch('') }}
            className={clsx(
              'flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors',
              type === t ? 'bg-twin-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-100 border'
            )}
          >
            <Icon size={16} /> {label}
          </NavLink>
        ))}
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
        <input
          type="text"
          placeholder={`Search ${type}s...`}
          value={search}
          onChange={e => { setSearch(e.target.value); setPage(1) }}
          className="w-full pl-10 pr-4 py-2.5 rounded-lg border text-sm focus:outline-none focus:ring-2 focus:ring-twin-500"
        />
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="flex justify-center py-12"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" /></div>
      ) : error ? (
        <div className="bg-red-50 text-red-700 p-4 rounded-lg flex items-center gap-2"><AlertCircle size={18} /> Failed to load entities</div>
      ) : (
        <>
          <div className="bg-white rounded-xl border overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b bg-gray-50">
                  {columns.map(col => (
                    <th key={col} className="py-3 px-4 text-xs font-semibold text-gray-500 uppercase">{col.replace(/_/g, ' ')}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.items?.map(item => (
                  <tr
                    key={item.id}
                    onClick={() => navigate(`/entities/${type}/${item.id}`)}
                    className="border-b last:border-0 hover:bg-twin-50 cursor-pointer transition-colors"
                  >
                    {columns.map(col => (
                      <td key={col} className="py-3 px-4 text-sm text-gray-700">{formatValue(col, item[col])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between text-sm text-gray-500">
            <span>Showing page {data.page} of {data.pages} ({data.total} total)</span>
            <div className="flex gap-2">
              <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}
                className="px-3 py-1.5 rounded border disabled:opacity-40 hover:bg-gray-100">
                <ChevronLeft size={16} />
              </button>
              <button onClick={() => setPage(p => Math.min(data.pages, p + 1))} disabled={page >= data.pages}
                className="px-3 py-1.5 rounded border disabled:opacity-40 hover:bg-gray-100">
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
