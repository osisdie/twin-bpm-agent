const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8873'

async function fetchAPI(path, options = {}) {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API Error: ${res.status}`)
  return res.json()
}

// Dashboard
export const getDashboardStats = () => fetchAPI('/api/v1/dashboard/stats')

// Entities
export const getEntities = (type, page = 1, pageSize = 20, search = '') => {
  const params = new URLSearchParams({ page, page_size: pageSize })
  if (search) params.set('search', search)
  return fetchAPI(`/api/v1/entities/${type}?${params}`)
}

export const getEntity = (type, id) => fetchAPI(`/api/v1/entities/${type}/${id}`)

export const getEntityGraph = (type, id) => fetchAPI(`/api/v1/entities/${type}/${id}/graph`)

export const getEntityTimeline = (type, id) => fetchAPI(`/api/v1/entities/${type}/${id}/timeline`)

// Governance
export const getLineage = (entityId) => fetchAPI(`/api/v1/lineage/${entityId}`)

export const getQualityReport = () => fetchAPI('/api/v1/quality/report')

export const getPipelines = (status = '') => {
  const params = status ? `?status=${status}` : ''
  return fetchAPI(`/api/v1/pipelines${params}`)
}

// Search
export const searchEntities = (q) => fetchAPI(`/api/v1/search?q=${encodeURIComponent(q)}`, { method: 'POST' })

// Agent Workflows
export const getWorkflowRuns = () => fetchAPI('/api/v1/workflows')
export const getWorkflowRun = (id) => fetchAPI(`/api/v1/workflows/${id}`)
export const getWorkflowStats = () => fetchAPI('/api/v1/workflows/stats')

// Health
export const getHealth = () => fetchAPI('/api/v1/health')
