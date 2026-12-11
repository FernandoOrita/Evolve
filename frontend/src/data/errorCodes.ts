export interface ErrorInfo {
  title: string
  description: string
  /** Couleurs du dégradé du grand numéro */
  colors: [string, string]
  emoji: string
}

/** Une page par code d'erreur que l'API peut renvoyer. */
export const ERROR_CODES: Record<number, ErrorInfo> = {
  400: {
    title: 'Requête invalide',
    description: "Le corps envoyé n'est pas celui attendu : {\"agentId\": \"…\"}.",
    colors: ['#fbbf24', '#f97316'],
    emoji: '🧾',
  },
  404: {
    title: 'Introuvable',
    description: "Le quart, l'agent ou la page demandée n'existe pas.",
    colors: ['#f472b6', '#fbbf24'],
    emoji: '🔍',
  },
  405: {
    title: 'Méthode non permise',
    description: "Cette URL existe, mais pas avec cette méthode HTTP.",
    colors: ['#a78bfa', '#f472b6'],
    emoji: '🚫',
  },
  409: {
    title: 'Quart complet',
    description: 'Le nombre de places (headcount) est déjà atteint : la réservation est refusée.',
    colors: ['#fb923c', '#f43f5e'],
    emoji: '🧱',
  },
  422: {
    title: 'Agent indisponible',
    description: 'Qualification manquante ou expirée, ou agent déjà pris sur un quart qui chevauche.',
    colors: ['#8b5cf6', '#ec4899'],
    emoji: '⛔',
  },
  500: {
    title: 'Erreur serveur',
    description: "L'API a rencontré une erreur inattendue.",
    colors: ['#f43f5e', '#b91c1c'],
    emoji: '💥',
  },
  503: {
    title: 'Service indisponible',
    description: "L'API ne répond pas.",
    colors: ['#94a3b8', '#f43f5e'],
    emoji: '🔌',
  },
}

export const FALLBACK_ERROR: ErrorInfo = {
  title: 'Erreur',
  description: "L'appel a échoué.",
  colors: ['#f472b6', '#22d3ee'],
  emoji: '⚠️',
}
