# ── Security group ────────────────────────────────────────────────────────────

resource "aws_security_group" "redis" {
  name        = "${var.name_prefix}-redis-sg"
  description = "Allow Redis from ECS tasks"
  vpc_id      = var.vpc_id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [var.allowed_sg_id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${var.name_prefix}-redis-sg" }
}

# ── Subnet group ─────────────────────────────────────────────────────────────

resource "aws_elasticache_subnet_group" "main" {
  name       = "${var.name_prefix}-redis-sg"
  subnet_ids = var.subnet_ids
  tags       = { Name = "${var.name_prefix}-redis-subnet-group" }
}

# ── ElastiCache Redis cluster ─────────────────────────────────────────────────

resource "aws_elasticache_replication_group" "main" {
  replication_group_id = "${var.name_prefix}-redis"
  description          = "Chief of Staff Redis (Celery broker + cache)"

  node_type            = var.node_type
  num_cache_clusters   = 1          # set to 2 for multi-AZ in production
  port                 = 6379
  engine_version       = "7.0"
  parameter_group_name = "default.redis7"

  subnet_group_name  = aws_elasticache_subnet_group.main.name
  security_group_ids = [aws_security_group.redis.id]

  at_rest_encryption_enabled = true
  transit_encryption_enabled = false  # set true if app supports TLS Redis

  automatic_failover_enabled = false  # set true when num_cache_clusters >= 2

  tags = { Name = "${var.name_prefix}-redis" }
}
