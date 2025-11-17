import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { apiClient } from '../../services/api'

export interface Ticket {
  id: number
  ticket_number: string
  title: string
  description: string
  priority: 'P0' | 'P1' | 'P2' | 'P3'
  status: 'open' | 'in_progress' | 'waiting_for_response' | 'resolved' | 'closed'
  category: string
  created_at: string
  updated_at?: string
  first_response_at?: string
  resolved_at?: string
  closed_at?: string
  due_at?: string
  creator: {
    id: number
    full_name: string
    email: string
  }
  assignee?: {
    id: number
    full_name: string
    email: string
  }
  conversations: any[]
}

interface TicketsState {
  tickets: Ticket[]
  currentTicket: Ticket | null
  loading: boolean
  error: string | null
  pagination: {
    total: number
    page: number
    size: number
    has_next: boolean
  }
  filters: {
    status?: string
    priority?: string
    assignee_id?: number
    search?: string
  }
}

const initialState: TicketsState = {
  tickets: [],
  currentTicket: null,
  loading: false,
  error: null,
  pagination: {
    total: 0,
    page: 1,
    size: 20,
    has_next: false,
  },
  filters: {},
}

// Async thunks
export const fetchTickets = createAsyncThunk(
  'tickets/fetchTickets',
  async (params: { page?: number; size?: number; filters?: any } = {}) => {
    const { page = 1, size = 20, filters = {} } = params
    const searchParams = new URLSearchParams({
      page: page.toString(),
      size: size.toString(),
      ...filters,
    })
    
    const response = await apiClient.get(`/api/v1/tickets?${searchParams}`)
    return response.data
  }
)

export const fetchTicket = createAsyncThunk(
  'tickets/fetchTicket',
  async (ticketId: number) => {
    const response = await apiClient.get(`/api/v1/tickets/${ticketId}`)
    return response.data
  }
)

export const createTicket = createAsyncThunk(
  'tickets/createTicket',
  async (ticketData: {
    title: string
    description: string
    priority: string
    category: string
    assignee_id?: number
    tags?: string[]
  }) => {
    const response = await apiClient.post('/api/v1/tickets', ticketData)
    return response.data
  }
)

export const updateTicket = createAsyncThunk(
  'tickets/updateTicket',
  async ({ ticketId, data }: { ticketId: number; data: any }) => {
    const response = await apiClient.put(`/api/v1/tickets/${ticketId}`, data)
    return response.data
  }
)

const ticketsSlice = createSlice({
  name: 'tickets',
  initialState,
  reducers: {
    setFilters: (state, action) => {
      state.filters = { ...state.filters, ...action.payload }
    },
    clearCurrentTicket: (state) => {
      state.currentTicket = null
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      // Fetch tickets
      .addCase(fetchTickets.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchTickets.fulfilled, (state, action) => {
        state.loading = false
        state.tickets = action.payload.tickets
        state.pagination = {
          total: action.payload.total,
          page: action.payload.page,
          size: action.payload.size,
          has_next: action.payload.has_next,
        }
      })
      .addCase(fetchTickets.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch tickets'
      })
      
      // Fetch single ticket
      .addCase(fetchTicket.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchTicket.fulfilled, (state, action) => {
        state.loading = false
        state.currentTicket = action.payload
      })
      .addCase(fetchTicket.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to fetch ticket'
      })
      
      // Create ticket
      .addCase(createTicket.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(createTicket.fulfilled, (state, action) => {
        state.loading = false
        state.tickets.unshift(action.payload)
      })
      .addCase(createTicket.rejected, (state, action) => {
        state.loading = false
        state.error = action.error.message || 'Failed to create ticket'
      })
      
      // Update ticket
      .addCase(updateTicket.fulfilled, (state, action) => {
        const index = state.tickets.findIndex(t => t.id === action.payload.id)
        if (index !== -1) {
          state.tickets[index] = action.payload
        }
        if (state.currentTicket?.id === action.payload.id) {
          state.currentTicket = action.payload
        }
      })
  },
})

export const { setFilters, clearCurrentTicket, clearError } = ticketsSlice.actions
export default ticketsSlice.reducer