variable "region" {
  description = "Région AWS"
  type        = string
  default     = "ca-central-1"
}

variable "project" {
  description = "Préfixe des noms de ressources"
  type        = string
  default     = "evolve"
}

variable "github_repository" {
  description = "Dépôt GitHub autorisé à se connecter à AWS (propriétaire/nom)"
  type        = string
  default     = "ErkinMehmet/Evolve"
}

variable "github_environment" {
  description = "Environnement GitHub du job de déploiement"
  type        = string
  default     = "dev"
}

variable "create_github_oidc_provider" {
  description = "false si le compte AWS a déjà un fournisseur OIDC token.actions.githubusercontent.com"
  type        = bool
  default     = true
}
