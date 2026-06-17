variable "name_prefix"  { type = string }
variable "environment"  { type = string }
variable "db_password"  { type = string; sensitive = true }
variable "app_domain"   { type = string }

output "secret_arn" { value = aws_secretsmanager_secret.app.arn }
