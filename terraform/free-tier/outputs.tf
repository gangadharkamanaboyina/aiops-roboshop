output "instance_id" {
  description = "EC2 instance ID (use with SSM Session Manager)"
  value       = aws_instance.app.id
}

output "public_ip" {
  description = "Public IPv4 address of the Roboshop host"
  value       = aws_instance.app.public_ip
}

output "frontend_url" {
  description = "Frontend URL (allow ~5-8 min for initial container builds on t3.micro)"
  value       = "http://${aws_instance.app.public_ip}"
}

output "aiops_health_url" {
  description = "AIOps FastAPI health endpoint"
  value       = "http://${aws_instance.app.public_ip}:8090/health"
}

output "grafana_url" {
  description = "Grafana URL (only active when enable_observability = true)"
  value       = var.enable_observability ? "http://${aws_instance.app.public_ip}:3000" : "disabled"
}

output "prometheus_url" {
  description = "Prometheus URL (only active when enable_observability = true)"
  value       = var.enable_observability ? "http://${aws_instance.app.public_ip}:9090" : "disabled"
}

output "ssm_connect_command" {
  description = "Keyless shell access via AWS Systems Manager Session Manager"
  value       = "aws ssm start-session --region ${var.aws_region} --target ${aws_instance.app.id}"
}

output "bootstrap_log_command" {
  description = "Check bootstrap progress inside the SSM session"
  value       = "sudo tail -f /var/log/roboshop-bootstrap.log"
}
