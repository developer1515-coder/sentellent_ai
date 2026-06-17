locals {
  # Build the DATABASE_URL from host, user, and DB name.
  # The password is injected from Secrets Manager at task runtime.
  db_url_prefix = "postgresql+asyncpg://${var.db_username}@${var.db_host}:5432/${var.db_name}"

  # Common env vars shared across all tasks (non-secret)
  common_env = [
    { name = "ENVIRONMENT",     value = var.environment },
    { name = "DEBUG",           value = "false" },
    { name = "LLM_PROVIDER",    value = "gemini" },
    { name = "GEMINI_MODEL",    value = "gemini-2.0-flash" },
    { name = "OPENAI_EMBEDDING_MODEL",      value = "text-embedding-3-small" },
    { name = "OPENAI_EMBEDDING_DIMENSIONS", value = "1536" },
    { name = "REDIS_URL",            value = var.redis_url },
    { name = "CELERY_BROKER_URL",    value = var.redis_url },
    { name = "CELERY_RESULT_BACKEND", value = var.redis_url },
    { name = "CORS_ORIGINS", value = jsonencode(["https://${var.app_domain}"]) },
    { name = "GOOGLE_REDIRECT_URI",
      value = "https://${var.app_domain}/api/v1/auth/google/callback" },
  ]

  # Secrets injected from AWS Secrets Manager (valueFrom = ARN#json_key)
  common_secrets = [
    { name = "SECRET_KEY",           valueFrom = "${var.secrets_arn}:SECRET_KEY::" },
    { name = "FERNET_KEY",           valueFrom = "${var.secrets_arn}:FERNET_KEY::" },
    { name = "GOOGLE_CLIENT_ID",     valueFrom = "${var.secrets_arn}:GOOGLE_CLIENT_ID::" },
    { name = "GOOGLE_CLIENT_SECRET", valueFrom = "${var.secrets_arn}:GOOGLE_CLIENT_SECRET::" },
    { name = "GEMINI_API_KEY",       valueFrom = "${var.secrets_arn}:GEMINI_API_KEY::" },
    { name = "OPENAI_API_KEY",       valueFrom = "${var.secrets_arn}:OPENAI_API_KEY::" },
    { name = "DATABASE_PASSWORD",    valueFrom = "${var.secrets_arn}:DATABASE_PASSWORD::" },
  ]
}

# ── CloudWatch Log Group ──────────────────────────────────────────────────────

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${var.name_prefix}"
  retention_in_days = 30
  tags              = { Name = "${var.name_prefix}-logs" }
}

# ── ECS Cluster ───────────────────────────────────────────────────────────────

resource "aws_ecs_cluster" "main" {
  name = var.name_prefix

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = { Name = var.name_prefix }
}

resource "aws_ecs_cluster_capacity_providers" "main" {
  cluster_name       = aws_ecs_cluster.main.name
  capacity_providers = ["FARGATE", "FARGATE_SPOT"]

  default_capacity_provider_strategy {
    capacity_provider = "FARGATE"
    weight            = 1
  }
}

# ── Security Group for ECS Tasks ──────────────────────────────────────────────

resource "aws_security_group" "api" {
  name        = "${var.name_prefix}-ecs-api-sg"
  description = "ECS tasks — allow traffic from ALB"
  vpc_id      = var.vpc_id

  ingress {
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [var.alb_security_group_id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${var.name_prefix}-ecs-api-sg" }
}

# ════════════════════════════════════════════════════════════════════════════
# Task Definitions
# ════════════════════════════════════════════════════════════════════════════

# ── API Task ──────────────────────────────────────────────────────────────────

resource "aws_ecs_task_definition" "api" {
  family                   = "${var.name_prefix}-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.api_cpu
  memory                   = var.api_memory
  execution_role_arn       = var.task_execution_role_arn
  task_role_arn            = var.task_role_arn

  container_definitions = jsonencode([{
    name      = "api"
    image     = var.ecr_image_uri
    essential = true

    portMappings = [{
      containerPort = 8000
      protocol      = "tcp"
    }]

    environment = concat(local.common_env, [
      { name = "DATABASE_URL",
        value = "postgresql+asyncpg://${var.db_username}:$(DATABASE_PASSWORD)@${var.db_host}:5432/${var.db_name}" },
    ])
    secrets = local.common_secrets

    command = ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000",
               "--workers", "2", "--log-level", "info"]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.app.name
        "awslogs-region"        = var.aws_region
        "awslogs-stream-prefix" = "api"
      }
    }
  }])

  tags = { Name = "${var.name_prefix}-api-task" }
}

# ── Celery Worker Task ────────────────────────────────────────────────────────

resource "aws_ecs_task_definition" "worker" {
  family                   = "${var.name_prefix}-worker"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.worker_cpu
  memory                   = var.worker_memory
  execution_role_arn       = var.task_execution_role_arn
  task_role_arn            = var.task_role_arn

  container_definitions = jsonencode([{
    name      = "worker"
    image     = var.ecr_image_uri
    essential = true

    environment = local.common_env
    secrets     = local.common_secrets

    command = [
      "celery", "-A", "app.application.workers.celery_app", "worker",
      "--loglevel=info",
      "--queues=embeddings,memory,ingestion,sync"
    ]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.app.name
        "awslogs-region"        = var.aws_region
        "awslogs-stream-prefix" = "worker"
      }
    }
  }])

  tags = { Name = "${var.name_prefix}-worker-task" }
}

# ── Celery Beat Task ──────────────────────────────────────────────────────────

resource "aws_ecs_task_definition" "beat" {
  family                   = "${var.name_prefix}-beat"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.worker_cpu
  memory                   = var.worker_memory
  execution_role_arn       = var.task_execution_role_arn
  task_role_arn            = var.task_role_arn

  container_definitions = jsonencode([{
    name      = "beat"
    image     = var.ecr_image_uri
    essential = true

    environment = local.common_env
    secrets     = local.common_secrets

    command = [
      "celery", "-A", "app.application.workers.celery_app", "beat",
      "--loglevel=info", "--schedule=/tmp/celerybeat-schedule"
    ]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.app.name
        "awslogs-region"        = var.aws_region
        "awslogs-stream-prefix" = "beat"
      }
    }
  }])

  tags = { Name = "${var.name_prefix}-beat-task" }
}

# ── DB Migration Task (run manually / via CI) ─────────────────────────────────

resource "aws_ecs_task_definition" "migrate" {
  family                   = "${var.name_prefix}-migrate"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = var.task_execution_role_arn
  task_role_arn            = var.task_role_arn

  container_definitions = jsonencode([{
    name      = "migrate"
    image     = var.ecr_image_uri
    essential = true

    environment = local.common_env
    secrets     = local.common_secrets

    command = ["alembic", "upgrade", "head"]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.app.name
        "awslogs-region"        = var.aws_region
        "awslogs-stream-prefix" = "migrate"
      }
    }
  }])

  tags = { Name = "${var.name_prefix}-migrate-task" }
}

# ════════════════════════════════════════════════════════════════════════════
# ECS Services
# ════════════════════════════════════════════════════════════════════════════

resource "aws_ecs_service" "api" {
  name            = "${var.name_prefix}-api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.api.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.alb_target_group_arn
    container_name   = "api"
    container_port   = 8000
  }

  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  lifecycle {
    ignore_changes = [desired_count]
  }

  tags = { Name = "${var.name_prefix}-api-service" }
}

resource "aws_ecs_service" "worker" {
  name            = "${var.name_prefix}-worker"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.worker.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.api.id]
    assign_public_ip = false
  }

  lifecycle {
    ignore_changes = [desired_count]
  }

  tags = { Name = "${var.name_prefix}-worker-service" }
}

resource "aws_ecs_service" "beat" {
  name            = "${var.name_prefix}-beat"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.beat.arn
  desired_count   = 1  # Always exactly 1 — multiple beats cause duplicate jobs
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [aws_security_group.api.id]
    assign_public_ip = false
  }

  tags = { Name = "${var.name_prefix}-beat-service" }
}

# ── Auto Scaling (API service) ────────────────────────────────────────────────

resource "aws_appautoscaling_target" "api" {
  max_capacity       = 5
  min_capacity       = 1
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.api.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "api_cpu" {
  name               = "${var.name_prefix}-api-cpu-scaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.api.resource_id
  scalable_dimension = aws_appautoscaling_target.api.scalable_dimension
  service_namespace  = aws_appautoscaling_target.api.service_namespace

  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    target_value = 70.0
  }
}
