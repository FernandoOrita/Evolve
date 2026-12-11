output "app_url" {
  description = "Adresse de l'application (frontend + /api)"
  value       = "https://${aws_cloudfront_distribution.main.domain_name}"
}

output "cloudfront_distribution_id" {
  description = "Pour invalider le cache après un déploiement du frontend"
  value       = aws_cloudfront_distribution.main.id
}

output "frontend_bucket" {
  description = "Bucket où copier frontend/dist"
  value       = aws_s3_bucket.frontend.bucket
}

output "ecs_cluster" {
  value = aws_ecs_cluster.main.name
}

output "ecs_service" {
  value = aws_ecs_service.backend.name
}

output "backend_log_group" {
  value = aws_cloudwatch_log_group.backend.name
}

output "db_endpoint" {
  value = aws_db_instance.main.endpoint
}

output "db_secret_arn" {
  description = "Secret Secrets Manager (géré par RDS) contenant l'utilisateur et le mot de passe"
  value       = aws_db_instance.main.master_user_secret[0].secret_arn
}
