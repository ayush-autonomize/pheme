import { configureStore } from '@reduxjs/toolkit'
import authSlice from './slices/authSlice'
import ticketsSlice from './slices/ticketsSlice'
import rotationsSlice from './slices/rotationsSlice'
import teamSlice from './slices/teamSlice'
import analyticsSlice from './slices/analyticsSlice'

export const store = configureStore({
  reducer: {
    auth: authSlice,
    tickets: ticketsSlice,
    rotations: rotationsSlice,
    team: teamSlice,
    analytics: analyticsSlice,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['auth/initializeAuth/fulfilled'],
      },
    }),
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch