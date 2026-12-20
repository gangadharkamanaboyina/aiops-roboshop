output "vpc_id" {
  description = "Provisioned VPC ID"
  value       = module.vpc.vpc_id
}

output "private_subnet_ids" {
  description = "Private subnet IDs hosting EKS workloads"
  value       = module.vpc.private_subnet_ids
}

output "db_subnet_ids" {
  description = "Private database subnet IDs"
  value       = module.vpc.db_subnet_ids
}

output "app_security_group_id" {
  description = "Internal application security group ID"
  value       = module.app_sg.sg_id
}

output "eks_cluster_name" {
  description = "Amazon EKS cluster name"
  value       = module.eks.cluster_name
}

output "eks_cluster_version" {
  description = "Amazon EKS Kubernetes version"
  value       = module.eks.cluster_version
}

output "eks_cluster_endpoint" {
  description = "Amazon EKS cluster API server endpoint"
  value       = module.eks.cluster_endpoint
}

output "ecr_registry_prefix" {
  description = "ECR registry prefix to pass to Helm global.imageRegistry"
  value       = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com/${var.project}"
}

output "ecr_repository_urls" {
  description = "Map of service name to ECR repository URL"
  value       = { for k, repo in aws_ecr_repository.services : k => repo.repository_url }
}

output "ebs_csi_role_arn" {
  description = "IAM role ARN used by the aws-ebs-csi-driver addon"
  value       = module.ebs_csi_irsa.iam_role_arn
}
