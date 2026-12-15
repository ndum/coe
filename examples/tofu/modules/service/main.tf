data "aws_region" "current" {}

# Task role and execution role, the lab allows no roles of your own
data "aws_iam_role" "lab" {
  name = "LabRole"
}

# The repository comes from the AWS CLI in chapter 6.1, so the images survive tofu destroy
data "aws_ecr_repository" "portal" {
  name = "coe-${var.code}-portal"
}

resource "aws_lb" "portal" {
  name               = "coe-${var.code}-alb"
  load_balancer_type = "application"
  subnets            = var.public_subnet_ids
  security_groups    = [var.alb_group_id]
}

# A task has no instance of its own, so the target group sends the requests to its address
resource "aws_lb_target_group" "portal" {
  name                 = "coe-${var.code}-portal"
  target_type          = "ip"
  port                 = 8080
  protocol             = "HTTP"
  vpc_id               = var.vpc_id
  deregistration_delay = 30

  health_check {
    path                = "/healthz"
    interval            = 10
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.portal.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.portal.arn
  }
}

# The container runs without root rights and listens on port 8080
resource "aws_vpc_security_group_ingress_rule" "web_portal" {
  security_group_id            = var.web_group_id
  description                  = "Portal container from the load balancer"
  ip_protocol                  = "tcp"
  from_port                    = 8080
  to_port                      = 8080
  referenced_security_group_id = var.alb_group_id
}

resource "aws_cloudwatch_log_group" "portal" {
  name              = "/ecs/coe-${var.code}-portal"
  retention_in_days = 7
}

resource "aws_ecs_cluster" "main" {
  name = "coe-${var.code}"
}

resource "aws_ecs_task_definition" "portal" {
  family                   = "coe-${var.code}-portal"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = data.aws_iam_role.lab.arn
  task_role_arn            = data.aws_iam_role.lab.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([{
    name         = "portal"
    image        = "${data.aws_ecr_repository.portal.repository_url}:${var.image_tag}"
    essential    = true
    portMappings = [{ containerPort = 8080, protocol = "tcp" }]

    # The settings of part 3, sorted by name as ECS returns them
    environment = [
      { name = "PORTAL_BUCKET", value = var.bucket },
      { name = "PORTAL_DB_HOST", value = var.db_host },
      { name = "PORTAL_DB_SECRET", value = var.db_secret_arn },
      { name = "PORTAL_EVENTS_TABLE", value = var.events_table },
      { name = "PORTAL_LANG", value = var.lang },
      { name = "PORTAL_OWNER", value = var.code },
    ]

    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.portal.name
        awslogs-region        = data.aws_region.current.region
        awslogs-stream-prefix = "portal"
      }
    }
  }])
}

resource "aws_ecs_service" "portal" {
  name                               = "coe-${var.code}-portal"
  cluster                            = aws_ecs_cluster.main.id
  task_definition                    = aws_ecs_task_definition.portal.arn
  desired_count                      = 2
  launch_type                        = "FARGATE"
  health_check_grace_period_seconds  = 60
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200

  # Every task gets an address in a public subnet, through which it fetches its image without a NAT gateway
  network_configuration {
    subnets          = var.public_subnet_ids
    security_groups  = [var.web_group_id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.portal.arn
    container_name   = "portal"
    container_port   = 8080
  }

  # A version whose tasks do not start is rolled back to the last one that ran
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  # The target group must belong to the listener before ECS registers the tasks in it
  depends_on = [aws_lb_listener.http]
}
