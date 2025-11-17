import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { apiClient } from '../../services/api'

export interface AnalyticsOverview {
  period: {
    start_date: string
    end_date: string
    days: number
  }
  ticket_summary: {
    total_created: number
    resolved: number
    closed: number
    currently_open: number
    resolution_rate: number
  }
  priority_breakdown: Record<string, number>
  performance_metrics: {
    avg_response_time_hours?: number
    avg_resolution_time_hours?: number
    sla_compliance_rate: number
    sla_breaches: number
  }
  team_performance: Array<{
    name: string
    tickets_assigned: number
    tickets_resolved: number
    resolution_rate: number
  }>
}

export interface AnalyticsTrends {
  period: {
    start_date: string
    end_date: string
    days: number
  }
  granularity: 'daily' | 'weekly'
  trends: Array<{
    date: string
    tickets_created: number
    tickets_resolved: number
  }>
}

export interface TeamWorkload {
  team_workload: Array<{
    team_member_id: number
    name: string
    open_tickets: number
    high_priority_tickets: number
    p0_tickets: number
    p1_tickets: number
    on_call_status?: {
      is_primary: boolean
      start_date: string
      end_date: string
    }
  }>
  summary: {
    total_open_tickets: number
    total_high_priority: number
    active_team_members: number
  }
}

interface AnalyticsState {
  overview: AnalyticsOverview | null
  trends: AnalyticsTrends | null
  workload: TeamWorkload | null
  loading: boolean
  error: string | null
}

const initialState: AnalyticsState = {
  overview: null,
  trends: null,
  workload: null,
  loading: false,
  error: null,
}

// Async thunks
export const fetchAnalyticsOverview = createAsyncThunk(
  'analytics/fetchAnalyticsOverview',
  async (days: number = 30) => {
    const response = await apiClient.get(`/api/v1/analytics/overview?days=${days}`)
    return response.data
  }
)

export const fetchAnalyticsTrends = createAsyncThunk(
  'analytics/fetchAnalyticsTrends',
  async (days: number = 30) => {
    const response = await apiClient.get(`/api/v1/analytics/trends?days=${days}`)
    return response.data
  }
)

export const fetchTeamWorkload = createAsyncThunk(
  'analytics/fetchTeamWorkload',
  async () => {
    const response = await apiClient.get('/api/v1/analytics/workload')
    return response.data
  }
)

const analyticsSlice = createSlice({
  name: 'analytics',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch analytics overview
      .addCase(fetchAnalyticsOverview.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchAnalyticsOverview.fulfilled, (state, action) => {
        state.loading = false
        state.overview = action.payload
      })
      .addCase(fetchAnalyticsOverview.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch analytics overview'
      })
      
      // Fetch analytics trends
      .addCase(fetchAnalyticsTrends.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchAnalyticsTrends.fulfilled, (state, action) => {
        state.loading = false
        state.trends = action.payload
      })
      .addCase(fetchAnalyticsTrends.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch analytics trends'
      })
      
      // Fetch team workload
      .addCase(fetchTeamWorkload.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchTeamWorkload.fulfilled, (state, action) => {
        state.loading = false
        state.workload = action.payload
      })
      .addCase(fetchTeamWorkload.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch team workload'
      })
  },
})

export const { clearError } = analyticsSlice.actions
export default analyticsSlice.reducer