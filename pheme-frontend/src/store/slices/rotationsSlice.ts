import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { apiClient } from '../../services/api'

export interface TeamMember {
  id: number
  full_name: string
  email: string
  role: string
}

export interface CurrentOnCall {
  primary?: TeamMember
  secondary?: TeamMember
  assignment_start: string
  assignment_end: string
}

export interface WeeklySchedule {
  week_start: string
  week_end: string
  calendar: Array<{
    date: string
    primary_assignee?: TeamMember
    secondary_assignee?: TeamMember
  }>
}

interface RotationsState {
  currentOnCall: CurrentOnCall | null
  weeklySchedule: WeeklySchedule | null
  loading: boolean
  error: string | null
}

const initialState: RotationsState = {
  currentOnCall: null,
  weeklySchedule: null,
  loading: false,
  error: null,
}

// Async thunks
export const fetchCurrentOnCall = createAsyncThunk(
  'rotations/fetchCurrentOnCall',
  async () => {
    const response = await apiClient.get('/api/v1/rotations/current')
    return response.data
  }
)

export const fetchWeeklySchedule = createAsyncThunk(
  'rotations/fetchWeeklySchedule',
  async (weekStart?: string) => {
    const params = weekStart ? `?week_start=${weekStart}` : ''
    const response = await apiClient.get(`/api/v1/rotations/schedule${params}`)
    return response.data
  }
)

const rotationsSlice = createSlice({
  name: 'rotations',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch current on-call
      .addCase(fetchCurrentOnCall.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchCurrentOnCall.fulfilled, (state, action) => {
        state.loading = false
        state.currentOnCall = action.payload
      })
      .addCase(fetchCurrentOnCall.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch current on-call'
      })
      
      // Fetch weekly schedule
      .addCase(fetchWeeklySchedule.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchWeeklySchedule.fulfilled, (state, action) => {
        state.loading = false
        state.weeklySchedule = action.payload
      })
      .addCase(fetchWeeklySchedule.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch weekly schedule'
      })
  },
})

export const { clearError } = rotationsSlice.actions
export default rotationsSlice.reducer