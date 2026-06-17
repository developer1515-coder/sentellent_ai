# ── General ──────────────────────────────────────────────────────────────────

variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (prod, staging)"
  type        = string
  default     = "prod"
}

variable "app_name" {
  description = "Short application name used in resource names"
  type        = string
  default     = "chief-of-staff"
}

variable "app_domain" {
  description = "Root domain for the app (e.g. chiefofstaff.ai)"
  type        = string
}

variable "api_domain" {
  description = "API subdomain (e.g. api.chiefofstaff.ai)"
  type        = string
}

# ── Networking ────────────────────────────────────────────────────────────────

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

# ── Certificates ─────────────────────────────────────────────────────────────

variable "acm_certificate_arn" {
  description = "ACM certificate ARN for the ALB (must be in same region)"
  type        = string
  default     = ""   # leave empty to skip HTTPS on ALB
}

variable "cloudfront_certificate_arn" {
  description = "ACM certificate ARN for CloudFront (must be in us-east-1)"
  type        = string
  default     = ""   # leave empty → CloudFront uses default *.cloudfront.net cert
}

# ── Database ──────────────────────────────────────────────────────────────────

variable "db_name" {
  description = "PostgreSQL database name"
  type        = string
  default     = "sentellent"
}

variable "db_username" {
  description = "PostgreSQL master username"
  type        = string
  default     = "postgres"
}

variable "rds_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.medium"
}

# ── Redis ─────────────────────────────────────────────────────────────────────

variable "redis_node_type" {
  description = "ElastiCache node type"
  type        = string
  default     = "cache.t3.micro"
}

# ── ECS sizing ────────────────────────────────────────────────────────────────

variable "api_cpu" {
  description = "CPU units for the API task (1024 = 1 vCPU)"
  type        = number
  default     = 512
}

variable "api_memory" {
  description = "Memory (MiB) for the API task"
  type        = number
  default     = 1024
}

variable "worker_cpu" {
  description = "CPU units for the Celery worker task"
  type        = number
  default     = 256
}

variable "worker_memory" {
  description = "Memory (MiB) for the Celery worker task"
  type        = number
  default     = 512
}
