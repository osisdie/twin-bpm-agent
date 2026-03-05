import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { searchEntities } from '../lib/api'
import { Search, Package, Users, ShoppingCart, Store, UserCheck, Warehouse } from 'lucide-react'

const ICONS = {
  product: Package,
  customer: Users,
  order: ShoppingCart,
  channel: Store,
  employee: UserCheck,
  inventory: Warehouse,
}

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) return
    setLoading(true)
    try {
      const data = await searchEntities(query)
      setResults(data)
    } catch {
      setResults({})
    }
    setLoading(false)
  }

  const totalResults = results
    ? Object.values(results).reduce((sum, arr) => sum + arr.length, 0)
    : 0

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Entity Search</h1>
        <p className="text-sm text-gray-500 mt-1">Query the unified Gold Layer — cross-entity search across the governed knowledge graph</p>
      </div>

      <form onSubmit={handleSearch} className="relative">
        <Search size={20} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400" />
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Search devices, accounts, assets..."
          className="w-full pl-12 pr-4 py-3.5 rounded-xl border-2 border-gray-200 text-base focus:outline-none focus:border-twin-500 transition-colors"
          autoFocus
        />
      </form>

      {loading && (
        <div className="flex justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-twin-600" />
        </div>
      )}

      {results && !loading && (
        <div className="space-y-4">
          <p className="text-sm text-gray-500">{totalResults} result{totalResults !== 1 ? 's' : ''} for "{query}"</p>

          {Object.entries(results).map(([type, items]) => {
            if (!items.length) return null
            const Icon = ICONS[type] || Package
            return (
              <div key={type}>
                <h3 className="text-sm font-semibold text-gray-600 uppercase mb-2 flex items-center gap-2">
                  <Icon size={16} /> {type}s ({items.length})
                </h3>
                <div className="space-y-2">
                  {items.map(item => (
                    <div
                      key={item.id}
                      onClick={() => navigate(`/entities/${type}/${item.id}`)}
                      className="bg-white rounded-lg border p-3 hover:bg-twin-50 cursor-pointer transition-colors"
                    >
                      <p className="font-medium text-gray-800">{item.name || item.order_number || item.warehouse}</p>
                      <p className="text-xs text-gray-400 mt-0.5">
                        {item.sku || item.account_id || item.code || item.employee_id || ''} · {item.source_system}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )
          })}

          {totalResults === 0 && <p className="text-center text-gray-400 py-8">No results found</p>}
        </div>
      )}
    </div>
  )
}
