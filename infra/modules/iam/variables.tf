variable "name_prefix" { type = string }
variable "aws_region"  { type = string }
variable "account_id"  { type = string }

output "task_execution_role_arn" { value = aws_iam_role.task_execution.arn }
output "task_role_arn"           { value = aws_iam_role.task.arn }
