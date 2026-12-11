variable "region" {
  description = "Région AWS"
  type        = string
  default     = "ca-central-1"
}

variable "project" {
  description = "Préfixe des noms de ressources (le dépôt ECR s'appelle <project>-backend)"
  type        = string
  default     = "evolve"
}

variable "environment" {
  description = "Nom de l'environnement"
  type        = string
  default     = "dev"
}

variable "backend_image_tag" {
  description = "Étiquette de l'image backend dans ECR (le SHA du commit, fourni par le pipeline)"
  type        = string
}

variable "vpc_cidr" {
  description = "Plage d'adresses du VPC"
  type        = string
  default     = "10.20.0.0/16"
}

# ---------------------------------------------------------------- Backend (ECS Fargate)

variable "backend_cpu" {
  description = "CPU de la tâche Fargate (1024 = 1 vCPU)"
  type        = number
  default     = 512
}

variable "backend_memory" {
  description = "Mémoire de la tâche Fargate (Mo)"
  type        = number
  default     = 1024
}

variable "backend_desired_count" {
  description = "Nombre de tâches backend"
  type        = number
  default     = 1
}

variable "web_concurrency" {
  description = "Workers gunicorn par tâche. Connexions max à la base = tâches x workers x (DB_POOL_SIZE + DB_MAX_OVERFLOW)"
  type        = number
  default     = 2
}

variable "seed_mode" {
  description = "SEED_MODE au démarrage du conteneur : if-empty, always ou never"
  type        = string
  default     = "if-empty"

  validation {
    condition     = contains(["if-empty", "always", "never"], var.seed_mode)
    error_message = "seed_mode : if-empty, always ou never."
  }
}

# ---------------------------------------------------------------- Base (RDS PostgreSQL)

variable "db_instance_class" {
  description = "Classe de l'instance RDS"
  type        = string
  default     = "db.t4g.micro"
}

variable "db_allocated_storage" {
  description = "Stockage initial (Go) ; il grandit automatiquement jusqu'à 5 fois cette taille"
  type        = number
  default     = 20
}

variable "db_deletion_protection" {
  description = "Empêche la suppression de la base (mettre true pour des données à garder)"
  type        = bool
  default     = false
}
