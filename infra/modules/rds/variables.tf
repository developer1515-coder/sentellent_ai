variable "name_prefix"    { type = string }
variable "vpc_id"         { type = string }
variable "subnet_ids"     { type = list(string) }
variable "allowed_sg_id"  { type = string }
variable "db_name"        { type = string }
variable "db_username"    { type = string }
variable "db_password"    { type = string; sensitive = true }
variable "instance_class" { type = string }

output "endpoint" { value = aws_db_instance.main.address }
output "sg_id"    { value = aws_security_group.rds.id }
