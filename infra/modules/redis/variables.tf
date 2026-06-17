variable "name_prefix"   { type = string }
variable "vpc_id"        { type = string }
variable "subnet_ids"    { type = list(string) }
variable "allowed_sg_id" { type = string }
variable "node_type"     { type = string }

output "endpoint" {
  value = aws_elasticache_replication_group.main.primary_endpoint_address
}
