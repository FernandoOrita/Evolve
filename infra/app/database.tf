# RDS PostgreSQL. Le mot de passe est généré et gardé par RDS dans Secrets Manager
# (manage_master_user_password) : il n'apparaît ni dans le code ni dans l'état Terraform.
# Les tables, index et contraintes sont créés par le backend au démarrage (PostgresStorage),
# puis seed.py importe data.seed.json si la base est vide.

resource "aws_db_subnet_group" "main" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier     = "${local.name}-pg"
  engine         = "postgres"
  engine_version = "17"
  instance_class = var.db_instance_class

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = var.db_allocated_storage * 5
  storage_type          = "gp3"
  storage_encrypted     = true

  db_name                     = "evolve"
  username                    = "evolve"
  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.db.id]
  publicly_accessible    = false
  multi_az               = false # dev ; true en production (bascule automatique sur une autre zone)

  backup_retention_period    = 7
  auto_minor_version_upgrade = true
  apply_immediately          = true

  deletion_protection       = var.db_deletion_protection
  skip_final_snapshot       = !var.db_deletion_protection
  final_snapshot_identifier = var.db_deletion_protection ? "${local.name}-pg-final" : null
}
