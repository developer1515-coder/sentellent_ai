output "alb_dns_name" {
  description = "DNS name of the Application Load Balancer (point your api_domain CNAME here)"
  value       = module.alb.alb_dns_name
}

output "cloudfront_domain" {
  description = "CloudFront distribution domain (point your app_domain CNAME here)"
  value       = module.cdn.cloudfront_domain_name
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (needed for cache invalidation)"
  value       = module.cdn.distribution_id
}

output "frontend_s3_bucket" {
  description = "S3 bucket name for frontend static assets"
  value       = module.cdn.s3_bucket_name
}

output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = module.ecr.repository_url
}

output "ecr_push_commands" {
  description = "Commands to authenticate and push the Docker image to ECR"
  value       = <<-EOT
    # 1. Authenticate Docker to ECR
    aws ecr get-login-password --region ${var.aws_region} | \
      docker login --username AWS --password-stdin ${module.ecr.repository_url}

    # 2. Build the image
    docker build -t ${module.ecr.repository_url}:latest ./backend

    # 3. Push
    docker push ${module.ecr.repository_url}:latest

    # 4. Force ECS services to redeploy (rolling update)
    aws ecs update-service --cluster ${local.name_prefix} \
      --service ${local.name_prefix}-api --force-new-deployment
    aws ecs update-service --cluster ${local.name_prefix} \
      --service ${local.name_prefix}-worker --force-new-deployment
    aws ecs update-service --cluster ${local.name_prefix} \
      --service ${local.name_prefix}-beat --force-new-deployment
  EOT
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint (private)"
  value       = module.rds.endpoint
  sensitive   = true
}

output "redis_endpoint" {
  description = "ElastiCache Redis endpoint (private)"
  value       = module.redis.endpoint
  sensitive   = true
}

output "secrets_manager_arn" {
  description = "ARN of the AWS Secrets Manager secret"
  value       = module.secrets.secret_arn
}

output "frontend_deploy_command" {
  description = "Command to deploy the built frontend to S3 + invalidate CloudFront"
  value       = <<-EOT
    # Build
    cd frontend && npm run build

    # Upload to S3
    aws s3 sync dist/ s3://${module.cdn.s3_bucket_name}/ --delete

    # Invalidate CloudFront cache
    aws cloudfront create-invalidation \
      --distribution-id ${module.cdn.distribution_id} \
      --paths "/*"
  EOT
}
