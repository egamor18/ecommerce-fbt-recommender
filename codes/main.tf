provider "aws" {
  region = var.aws_region
}

##################################
# IAM Role + Policy for Lambda
##################################
resource "aws_iam_role" "lambda_role" {
  name = "${var.lambda_function_name}-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_policy" "lambda_policy" {
  name = "${var.lambda_function_name}-policy"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["logs:CreateLogGroup","logs:CreateLogStream","logs:PutLogEvents"]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = ["personalize:GetRecommendations"]
        Resource = var.recommender_arn
      },
      {
        Effect = "Allow"
        Action = ["s3:GetObject"]
        Resource = "arn:aws:s3:::${var.items_csv_bucket}/${var.items_csv_key}"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "attach" {
  role       = aws_iam_role.lambda_role.name
  policy_arn = aws_iam_policy.lambda_policy.arn
}

##################################
# Lambda Function
##################################
resource "aws_lambda_function" "recommender" {
  function_name = var.lambda_function_name
  role          = aws_iam_role.lambda_role.arn
  handler       = "lambda_function.lambda_handler"
  runtime       = "python3.12"
  filename      = "lambda.zip"
  source_code_hash = filebase64sha256("lambda.zip")
  memory_size   = 512
  timeout       = 30

  environment {
    variables = {
      RECOMMENDER_ARN  = var.recommender_arn
      ITEMS_CSV_BUCKET = var.items_csv_bucket
      ITEMS_CSV_KEY    = var.items_csv_key
      TOP_K            = tostring(var.top_k)
    }
  }
}

##################################
# HTTP API with CORS
##################################
resource "aws_apigatewayv2_api" "http_api" {
  name          = "recommender-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_headers = ["Content-Type","Authorization"]
    allow_methods = ["POST","OPTIONS"]
    allow_origins = ["*"]
    max_age       = 3600
  }
}

##################################
# Lambda Integration (AWS_PROXY)
##################################
resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id                 = aws_apigatewayv2_api.http_api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.recommender.invoke_arn
  payload_format_version = "2.0"
}

##################################
# Route: POST /recommend
##################################
resource "aws_apigatewayv2_route" "recommendation_route" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /recommend"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

##################################
# Stage
##################################
resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}

##################################
# Lambda Permission
##################################
resource "aws_lambda_permission" "api_gateway_permission" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.recommender.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http_api.execution_arn}/*/*"
}

