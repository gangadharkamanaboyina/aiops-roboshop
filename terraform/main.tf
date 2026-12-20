locals {
  common_tags = {
    Project = var.project
    Env     = var.env
  }
}

module "vpc" {
  source = "git::https://github.com/gangadharkamanaboyina/terraform-module-vpc.git?ref=0cc4ae7"

  project              = var.project
  env                  = var.env
  vpc_cidr             = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  db_subnet_cidrs      = var.db_subnet_cidrs
  tags                 = local.common_tags
}

module "app_sg" {
  source = "git::https://github.com/gangadharkamanaboyina/terraform-module-sg.git?ref=7fe3bb3"

  project             = var.project
  env                 = var.env
  name                = "${var.project}-${var.env}-app-sg"
  vpc_id              = module.vpc.vpc_id
  ingress_ports       = [80, 443, 8080, 8090]
  ingress_cidr_blocks = [var.vpc_cidr]
  egress_ports        = [0]
  egress_cidr_blocks  = ["0.0.0.0/0"]
  tags                = local.common_tags
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.24"

  cluster_name    = "${var.project}-${var.env}"
  cluster_version = var.cluster_version

  vpc_id                   = module.vpc.vpc_id
  subnet_ids               = module.vpc.private_subnet_ids
  control_plane_subnet_ids = module.vpc.private_subnet_ids

  cluster_endpoint_private_access      = true
  cluster_endpoint_public_access       = length(var.eks_public_access_cidrs) > 0
  cluster_endpoint_public_access_cidrs = var.eks_public_access_cidrs

  enable_irsa                              = true
  enable_cluster_creator_admin_permissions = true

  cluster_addons = {
    coredns = {
      most_recent = true
    }
    kube-proxy = {
      most_recent = true
    }
    vpc-cni = {
      most_recent = true
    }
    aws-ebs-csi-driver = {
      most_recent              = true
      service_account_role_arn = module.ebs_csi_irsa.iam_role_arn
    }
  }

  eks_managed_node_groups = {
    default = {
      name           = "${var.project}-${var.env}-ng"
      instance_types = var.node_instance_types
      min_size       = var.node_min_size
      max_size       = var.node_max_size
      desired_size   = var.node_desired_size
    }
  }

  tags = local.common_tags
}

module "ebs_csi_irsa" {
  source  = "terraform-aws-modules/iam/aws//modules/iam-role-for-service-accounts-eks"
  version = "~> 5.44"

  role_name             = "${var.project}-${var.env}-ebs-csi"
  attach_ebs_csi_policy = true

  oidc_providers = {
    main = {
      provider_arn               = module.eks.oidc_provider_arn
      namespace_service_accounts = ["kube-system:ebs-csi-controller-sa"]
    }
  }

  tags = local.common_tags
}

resource "aws_ecr_repository" "services" {
  for_each = toset(var.service_images)

  name                 = "${var.project}/${each.key}"
  image_tag_mutability = var.ecr_image_tag_mutability
  force_delete         = var.env != "prod"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = local.common_tags
}

resource "aws_ecr_lifecycle_policy" "services" {
  for_each   = aws_ecr_repository.services
  repository = each.value.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last ${var.ecr_max_image_count} images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = var.ecr_max_image_count
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

data "aws_caller_identity" "current" {}
