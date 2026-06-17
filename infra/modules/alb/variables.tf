variable "name_prefix"       { type = string }
variable "vpc_id"            { type = string }
variable "public_subnet_ids" { type = list(string) }
variable "certificate_arn"   { type = string; default = "" }

output "alb_dns_name"       { value = aws_lb.main.dns_name }
output "alb_zone_id"        { value = aws_lb.main.zone_id }
output "alb_security_group_id" { value = aws_security_group.alb.id }
output "target_group_arn"   { value = aws_lb_target_group.api.arn }
