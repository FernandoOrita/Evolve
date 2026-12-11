# Backend Flask/gunicorn sur ECS Fargate, avec l'image construite par le pipeline (backend/Dockerfile).
# Au démarrage, le conteneur lance seed.py puis gunicorn (CMD du Dockerfile).

data "aws_ecr_repository" "backend" {
  name = "${var.project}-backend" # créé par infra/bootstrap
}

resource "aws_cloudwatch_log_group" "backend" {
  name              = "/ecs/${local.name}-backend"
  retention_in_days = 14
}

resource "aws_ecs_cluster" "main" {
  name = local.name

  setting {
    name  = "containerInsights"
    value = "disabled" # métriques détaillées payantes ; à activer au besoin
  }
}

# ---------------------------------------------------------------- Rôle d'exécution
# Utilisé par ECS (pas par l'application) : tirer l'image, écrire les journaux, lire le secret de la base.

data "aws_iam_policy_document" "ecs_tasks_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${local.name}-backend-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_trust.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

data "aws_iam_policy_document" "read_db_secret" {
  statement {
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_db_instance.main.master_user_secret[0].secret_arn]
  }
}

resource "aws_iam_role_policy" "read_db_secret" {
  name   = "read-db-secret"
  role   = aws_iam_role.execution.id
  policy = data.aws_iam_policy_document.read_db_secret.json
}

# ---------------------------------------------------------------- Tâche et service

locals {
  db_secret_arn = aws_db_instance.main.master_user_secret[0].secret_arn
}

resource "aws_ecs_task_definition" "backend" {
  family                   = "${local.name}-backend"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.backend_cpu
  memory                   = var.backend_memory
  execution_role_arn       = aws_iam_role.execution.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64" # images construites sur les machines x86 de GitHub Actions
  }

  container_definitions = jsonencode([{
    name      = "backend"
    image     = "${data.aws_ecr_repository.backend.repository_url}:${var.backend_image_tag}"
    essential = true

    portMappings = [{ containerPort = 5000, protocol = "tcp" }]

    environment = [
      { name = "STORAGE", value = "postgres" },
      { name = "POSTGRES_HOST", value = aws_db_instance.main.address },
      { name = "POSTGRES_PORT", value = tostring(aws_db_instance.main.port) },
      { name = "POSTGRES_DB", value = aws_db_instance.main.db_name },
      { name = "SEED_MODE", value = var.seed_mode },
      { name = "WEB_CONCURRENCY", value = tostring(var.web_concurrency) },
      { name = "GUNICORN_THREADS", value = "4" },
      # Connexions par worker : 5 + 2. Avec 2 workers : 14 par tâche (db.t4g.micro en accepte ~80)
      { name = "DB_POOL_SIZE", value = "5" },
      { name = "DB_MAX_OVERFLOW", value = "2" },
    ]

    # Lus par ECS dans le secret JSON géré par RDS ({"username": ..., "password": ...})
    secrets = [
      { name = "POSTGRES_USER", valueFrom = "${local.db_secret_arn}:username::" },
      { name = "POSTGRES_PASSWORD", valueFrom = "${local.db_secret_arn}:password::" },
    ]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.backend.name
        awslogs-region        = var.region
        awslogs-stream-prefix = "backend"
      }
    }
  }])
}

resource "aws_ecs_service" "backend" {
  name            = "backend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.backend.arn
  desired_count   = var.backend_desired_count
  launch_type     = "FARGATE"

  # seed.py attend la base jusqu'à ~60 s avant que gunicorn réponde
  health_check_grace_period_seconds = 120

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.backend.id]
    assign_public_ip = true # pas de NAT : l'IP publique sert à joindre ECR, Secrets Manager, CloudWatch
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "backend"
    container_port   = 5000
  }

  # Nouvelle version qui ne démarre pas -> retour automatique à la précédente
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  # « terraform apply » attend que la nouvelle version soit en service (ou échoue)
  wait_for_steady_state = true

  depends_on = [aws_lb_listener_rule.from_cloudfront]
}
