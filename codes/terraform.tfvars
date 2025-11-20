recommender_arn      = "arn:aws:personalize:REGION:ACCOUNT_ID:recommender/your_recommender_name"
lambda_function_name = "fbt-recommender-lambda"
api_gateway          = "https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com/test/recommend"
aws_region           = "eu-central-1"

items_csv_bucket     = "your-training-bucket-name"
items_csv_key        = "interactions_cleaned.csv"

top_k                = 5
