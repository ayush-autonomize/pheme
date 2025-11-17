import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { apiClient } from '../../services/api'

export interface TeamMember {
  id: number
  keycloak_user_id: string
  email: string
  full_name: string
  role: 'admin' | 'support_agent' | 'viewer'
  is_active: boolean
  slack_user_id?: string
  timezone: string
  created_at: string
  updated_at?: string
}

interface TeamState {
  members: TeamMember[]
  loading: boolean
  error: string | null
}

const initialState: TeamState = {
  members: [],
  loading: false,
  error: null,
}

// Async thunks
export const fetchTeamMembers = createAsyncThunk(
  'team/fetchTeamMembers',
  async (includeInactive: boolean = false) => {
    const params = includeInactive ? '?include_inactive=true' : ''
    const response = await apiClient.get(`/api/v1/team${params}`)
    return response.data.members
  }
)

export const createTeamMember = createAsyncThunk(
  'team/createTeamMember',
  async (memberData: {
    keycloak_user_id: string
    email: string
    full_name: string
    role: string
    slack_user_id?: string
    timezone?: string
  }) => {
    const response = await apiClient.post('/api/v1/team', memberData)
    return response.data
  }
)

export const updateTeamMember = createAsyncThunk(
  'team/updateTeamMember',
  async ({ memberId, data }: { memberId: number; data: any }) => {
    const response = await apiClient.put(`/api/v1/team/${memberId}`, data)
    return response.data
  }
)

export const deactivateTeamMember = createAsyncThunk(
  'team/deactivateTeamMember',
  async (memberId: number) => {
    await apiClient.delete(`/api/v1/team/${memberId}`)
    return memberId
  }
)

const teamSlice = createSlice({
  name: 'team',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch team members
      .addCase(fetchTeamMembers.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchTeamMembers.fulfilled, (state, action) => {
        state.loading = false
        state.members = action.payload
      })
      .addCase(fetchTeamMembers.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch team members'
      })
      
      // Create team member
      .addCase(createTeamMember.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(createTeamMember.fulfilled, (state, action) => {
        state.loading = false
        state.members.push(action.payload)
      })
      .addCase(createTeamMember.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to create team member'
      })
      
      // Update team member
      .addCase(updateTeamMember.fulfilled, (state, action) => {
        const index = state.members.findIndex(m => m.id === action.payload.id)
        if (index !== -1) {
          state.members[index] = action.payload
        }
      })
      
      // Deactivate team member
      .addCase(deactivateTeamMember.fulfilled, (state, action) => {
        const index = state.members.findIndex(m => m.id === action.payload)
        if (index !== -1) {
          state.members[index].is_active = false
        }
      })
  },
})

export const { clearError } = teamSlice.actions
export default teamSlice.reducer