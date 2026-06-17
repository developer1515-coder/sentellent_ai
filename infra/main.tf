terraform {
  required_version = ">= 1.7.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # Remote state — created by bootstrap/
  backend "s3" {
    bucket         = "chief-of-staff-tfstate"   # set in bootstrap/
    key            = "prod/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "chief-of-staff-tflock"
    encrypt        = true
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "chief-of-staff"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# ── Data sources ─────────────────────────────────────────────────────────────

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

# ── Random suffix for globally-unique names ──────────────────────────────────

resource "random_id" "suffix" {
  byte_length = 4
}

# ── Locals ───────────────────────────────────────────────────────────────────

locals {
  name_prefix = "${var.app_name}-${var.environment}"
  account_id  = data.aws_caller_identity.current.account_id
  azs         = slice(data.aws_availability_zones.available.names, 0, 2)
}

# ════════════════════════════════════════════════════════════════════════════
# MODULES
# ════════════════════════════════════════════════════════════════════════════

module "vpc" {
  source      = "./modules/vpc"
  name_prefix = local.name_prefix
  azs         = local.azs
  vpc_cidr    = var.vpc_cidr
}

module "iam" {
  source      = "./modules/iam"
  name_prefix = local.name_prefix
  aws_region  = var.aws_region
  account_id  = local.account_id
}

module "ecr" {
  source      = "./modules/ecr"
  name_prefix = local.name_prefix
}

module "secrets" {
  source       = "./modules/secrets"
  name_prefix  = local.name_prefix
  environment  = var.environment
  db_password  = random_password.db.result
  app_domain   = var.app_domain
}

module "rds" {
  source            = "./modules/rds"
  name_prefix       = local.name_prefix
  vpc_id            = module.vpc.vpc_id
  subnet_ids        = module.vpc.private_subnet_ids
  allowed_sg_id     = module.ecs.api_security_group_id
  db_name           = var.db_name
  db_username       = var.db_username
  db_password       = random_password.db.result
  instance_class    = var.rds_instance_class
}

module "redis" {
  source        = "./modules/redis"
  name_prefix   = local.name_prefix
  vpc_id        = module.vpc.vpc_id
  subnet_ids    = module.vpc.private_subnet_ids
  allowed_sg_id = module.ecs.api_security_group_id
  node_type     = var.redis_node_type
}

module "alb" {
  source           = "./modules/alb"
  name_prefix      = local.name_prefix
  vpc_id           = module.vpc.vpc_id
  public_subnet_ids = module.vpc.public_subnet_ids
  certificate_arn  = var.acm_certificate_arn
}

module "ecs" {
  source               = "./modules/ecs"
  name_prefix          = local.name_prefix
  aws_region           = var.aws_region
  vpc_id               = module.vpc.vpc_id
  private_subnet_ids   = module.vpc.private_subnet_ids
  alb_security_group_id = module.alb.alb_security_group_id
  alb_target_group_arn  = module.alb.target_group_arn
  ecr_image_uri        = "${module.ecr.repository_url}:latest"
  task_execution_role_arn = module.iam.task_execution_role_arn
  task_role_arn        = module.iam.task_role_arn
  secrets_arn          = module.secrets.secret_arn
  db_host              = module.rds.endpoint
  db_name              = var.db_name
  db_username          = var.db_username
  redis_url            = "redis://${module.redis.endpoint}:6379/0"
  app_domain           = var.app_domain
  environment          = var.environment

  # Sizing
  api_cpu      = var.api_cpu
  api_memory   = var.api_memory
  worker_cpu   = var.worker_cpu
  worker_memory = var.worker_memory
}

module "cdn" {
  source          = "./modules/cdn"
  name_prefix     = local.name_prefix
  environment     = var.environment
  api_domain      = var.api_domain
  certificate_arn = var.cloudfront_certificate_arn   # must be in us-east-1
}

# ── DB password (managed by Terraform, stored in Secrets Manager) ─────────────

resource "random_password" "db" {
  length           = 32
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}
