import Keycloak from 'keycloak-js'

// Keycloak configuration
const keycloakConfig = {
  url: import.meta.env.VITE_KEYCLOAK_URL || 'https://auth-dev.autonomize.ai',
  realm: import.meta.env.VITE_KEYCLOAK_REALM || 'genesis',
  clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID || 'pheme-frontend',
}

// Initialize Keycloak instance
export const keycloak = new Keycloak(keycloakConfig)

// Keycloak initialization options
export const keycloakInitOptions = {
  onLoad: 'check-sso' as const,
  //silentCheckSsoRedirectUri: window.location.origin + '/silent-check-sso.html',
  checkLoginIframe: false,
  //pkceMethod: 'S256' as const,
}

export default keycloak