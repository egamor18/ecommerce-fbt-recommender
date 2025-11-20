import boto3
import csv
import io
import json
import os

# ---------------------------
# Environment Variables
# ---------------------------
# ARN of the deployed Amazon Personalize recommender (FBT or SIMS, etc.)
RECOMMENDER_ARN = os.environ["RECOMMENDER_ARN"]

# S3 bucket where the item metadata (CSV) lives
ITEMS_CSV_BUCKET = os.environ["ITEMS_CSV_BUCKET"]

# Key (file path) of the CSV inside the bucket
ITEMS_CSV_KEY = os.environ["ITEMS_CSV_KEY"]

# Number of top recommended items to fetch (default: 5)
TOP_K = int(os.environ.get("TOP_K", "5"))

# ---------------------------
# AWS Clients
# ---------------------------
s3 = boto3.client("s3")                       # S3 client for reading metadata file
personalize = boto3.client("personalize-runtime")  # Runtime client to call get_recommendations()

# ---------------------------
# Load itemId → description mapping
# ---------------------------
def load_items_mapping():
    """
    Loads the items CSV from S3 and builds a dict:
    { "ITEM_ID": "DESCRIPTION", ... }
    This allows the Lambda to enrich Personalize recommendations
    with human-readable item descriptions.
    """
    try:
        # Pull file from S3
        response = s3.get_object(Bucket=ITEMS_CSV_BUCKET, Key=ITEMS_CSV_KEY)

        # Read file content
        content = response['Body'].read().decode('utf-8')

        # Parse CSV rows into a dictionary
        reader = csv.DictReader(io.StringIO(content))
        return {row['ITEM_ID']: row['DESCRIPTION'] for row in reader}

    except Exception as e:
        print(f"Error loading items mapping: {e}")
        return {}

# Load mapping once (cached across Lambda invocations where possible)
ITEMS_MAPPING = load_items_mapping()


# ---------------------------
# Lambda Handler
# ---------------------------
def lambda_handler(event, context):
    """
    Entry point for the Lambda.
    Accepts JSON with either:
        { "itemId": "123" }
        or
        { "itemIds": ["123", "456"] }
    Returns:
        Top-K recommended items + their descriptions.
    """

    # -----------------------------------
    # Handle CORS preflight OPTIONS request
    # -----------------------------------
    if event.get("requestContext", {}).get("http", {}).get("method") == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
                "Access-Control-Allow-Methods": "POST,OPTIONS"
            },
            "body": ""
        }

    # -----------------------------------
    # Parse JSON input
    # -----------------------------------
    try:
        body = event.get("body")
        body = json.loads(body) if body else event
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "Invalid JSON"})
        }

    # -----------------------------------
    # Support both {itemId} and {itemIds}
    # -----------------------------------
    item_ids = body.get("itemIds") or [body.get("itemId")]

    # Validate the input
    if not item_ids or not item_ids[0]:
        return {
            "statusCode": 400,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "Missing 'itemId' or 'itemIds'"})
        }

    input_item_id = item_ids[0]

    # -----------------------------------
    # Call Amazon Personalize Recommender
    # -----------------------------------
    try:
        resp = personalize.get_recommendations(
            recommenderArn=RECOMMENDER_ARN,
            itemId=input_item_id,
            numResults=TOP_K
        )

    # Common error: wrong ARN or ARN deleted
    except personalize.exceptions.ResourceNotFoundException as e:
        return {
            "statusCode": 404,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

    # Common error: invalid itemId or wrong schema
    except personalize.exceptions.InvalidInputException as e:
        return {
            "statusCode": 400,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

    # Unexpected AWS or runtime errors
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

    # -----------------------------------
    # Enrich recommendations with description
    # -----------------------------------
    recommendations = [
        {
            "itemId": rec["itemId"],
            "description": ITEMS_MAPPING.get(rec["itemId"], "")
        }
        for rec in resp.get("itemList", [])
    ]

    # -----------------------------------
    # Final response
    # -----------------------------------
    return {
        "statusCode": 200,
        "headers": {"Access-Control-Allow-Origin": "*"},
        "body": json.dumps({
            "selected_items": [input_item_id],
            "recommendations": recommendations
        })
    }
