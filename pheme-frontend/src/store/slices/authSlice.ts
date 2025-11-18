import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import keycloak, { keycloakInitOptions } from '../../config/keycloak'
import { apiClient } from '../../services/api'

let keycloakInitialized = false
export interface User {
  id: number
  keycloak_user_id: string
  email: string
  full_name: string
  role: string
  is_active: boolean
  created_at: string
  updated_at?: string
}

interface AuthState {
  isInitialized: boolean
  isAuthenticated: boolean
  user: User | null
  token: string | null
  loading: boolean
  error: string | null
}

const initialState: AuthState = {
  isInitialized: false,
  isAuthenticated: false,
  user: null,
  token: null,
  loading: false,
  error: null,
}

// Initialize Keycloak and get user info
export const initializeAuth = createAsyncThunk(
  'auth/initializeAuth',
  async (_, { rejectWithValue }) => {
    try {
      // 👇 only init once
      if (!keycloakInitialized) {
        console.log('Keycloak not initialized, initializing now...')
        const authenticated = await keycloak.init(keycloakInitOptions)
        console.log('Keycloak initialized:', authenticated)
        keycloakInitialized = true

        if (authenticated) {
          if (keycloak.token) {
            apiClient.defaults.headers.common['Authorization'] = `Bearer ${keycloak.token}`
          }

          const response = await apiClient.get('/api/v1/auth/me')
          setupTokenRefresh()

          return {
            isAuthenticated: true,
            user: response.data,
            token: keycloak.token || null,
          }
        } else {
          return {
            isAuthenticated: false,
            user: null,
            token: null,
          }
        }
      } else {
        // already initialized – just reuse status/token
        if (keycloak.authenticated && keycloak.token) {
          apiClient.defaults.headers.common['Authorization'] = `Bearer ${keycloak.token}`
          const response = await apiClient.get('/api/v1/auth/me')

          return {
            isAuthenticated: true,
            user: response.data,
            token: keycloak.token || null,
          }
        }

        return {
          isAuthenticated: false,
          user: null,
          token: null,
        }
      }
    } catch (error: any) {
      console.error('Auth initialization failed:', error)
      return rejectWithValue(error.response?.data?.detail || 'Authentication failed')
    }
  }
)


// Login action
export const login = createAsyncThunk(
  'auth/login',
  async (_, { rejectWithValue }) => {
    try {
      await keycloak.login()
      return {}
    } catch (error: any) {
      return rejectWithValue('Login failed')
    }
  }
)

// Logout action
export const logout = createAsyncThunk(
  'auth/logout',
  async (_, { rejectWithValue }) => {
    try {
      await keycloak.logout()
      return {}
    } catch (error: any) {
      return rejectWithValue('Logout failed')
    }
  }
)

// Refresh token action
export const refreshToken = createAsyncThunk(
  'auth/refreshToken',
  async (_, { rejectWithValue }) => {
    try {
      const refreshed = await keycloak.updateToken(5)
      if (refreshed && keycloak.token) {
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${keycloak.token}`
        return { token: keycloak.token }
      }
      return { token: keycloak.token || null }
    } catch (error: any) {
      console.error('Token refresh failed:', error)
      return rejectWithValue('Token refresh failed')
    }
  }
)

// Setup automatic token refresh
function setupTokenRefresh() {
  // Refresh token when it expires in 30 seconds
  setInterval(() => {
    if (keycloak.authenticated) {
      keycloak.updateToken(30).catch((error) => {
        console.error('Failed to refresh token:', error)
        // Force login if token refresh fails
        keycloak.login()
      })
    }
  }, 60000) // Check every minute
}

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
    updateToken: (state, action: PayloadAction<string>) => {
      state.token = action.payload
      if (action.payload) {
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${action.payload}`
      }
    },
  },
  extraReducers: (builder) => {
    builder
      // Initialize auth
      .addCase(initializeAuth.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(initializeAuth.fulfilled, (state, action) => {
        state.loading = false
        state.isInitialized = true
        state.isAuthenticated = action.payload.isAuthenticated
        state.user = action.payload.user
        state.token = action.payload.token
      })
      .addCase(initializeAuth.rejected, (state, action) => {
        state.loading = false
        state.isInitialized = true
        state.isAuthenticated = false
        state.error = action.payload as string
      })
      
      // Login
      .addCase(login.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(login.fulfilled, (state) => {
        state.loading = false
      })
      .addCase(login.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
      })
      
      // Logout
      .addCase(logout.fulfilled, (state) => {
        state.isAuthenticated = false
        state.user = null
        state.token = null
        delete apiClient.defaults.headers.common['Authorization']
      })
      
      // Refresh token
      .addCase(refreshToken.fulfilled, (state, action) => {
        state.token = action.payload.token
      })
  },
})

export const { clearError, updateToken } = authSlice.actions
export default authSlice.reducer