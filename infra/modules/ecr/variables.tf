variable "name_prefix" { type = string }
output "repository_url" { value = aws_ecr_repository.app.repository_url }
