
---

# ⚙️ Running the Terraform Code

This project uses **Terraform** to deploy the backend infrastructure for the FBT recommendation system, including:

* AWS Lambda function for backend inference
* API Gateway HTTP API
* IAM roles and policies
* S3 buckets for storing data

> **Note:** The Amazon Personalize pipeline (dataset group, dataset import, FBT recommender) is **created manually** in the AWS Console because Terraform (AWS provider) does not fully support Personalize resources.

---

## 1. Prerequisites

* [Terraform](https://developer.hashicorp.com/terraform/downloads) installed (v1.5+ recommended)
* AWS CLI configured with credentials and permissions to create Lambda, API Gateway, IAM, and S3 resources
* Two S3 buckets:

  1. **Frontend bucket** → React build + `products.json`
  2. **Training bucket** → `interactions_cleaned.csv`

---

## 2. Project Structure

```
terraform/
├── main.tf            # Lambda, API Gateway, IAM
├── variables.tf       # All input variables
├── terraform.tfvars   # Environment-specific values
└── outputs.tf         # API endpoint output
```

---

## 3. Configure Terraform Variables

Update `terraform.tfvars` with your environment-specific values:

```hcl
aws_region           = "eu-central-1"
lambda_function_name = "fbt-recommender-lambda"
api_gateway          = "fbt-api-gateway"

items_s3_bucket      = "gamor-recommender-systems2"
items_csv_key        = "interactions_cleaned.csv"

top_k                = 5
dataset_group_name   = "online_retail_dataset_group"
```

> **Note:** `recommender_arn` is obtained after manually creating the FBT recommender in Personalize.

---

## 4. Initialize Terraform

From the root folder, run:

```bash
terraform init
```

This will initialize providers and download necessary plugins.

---

## 5. Validate Configuration

Check for syntax errors or missing variables:

```bash
terraform validate
```

---

## 6. Preview the Plan

Review what Terraform will create:

```bash
terraform plan
```

Ensure that the Lambda, API Gateway, and IAM resources look correct.

---

## 7. Apply the Terraform Plan

Deploy the resources:

```bash
terraform apply
```

Terraform will show a summary. Type `yes` to confirm.

After deployment, the Lambda function, API Gateway, and associated IAM roles will be created.

---

## 8. Output

Terraform outputs the **API endpoint**:

```text
api_endpoint = https://<api-id>.execute-api.eu-central-1.amazonaws.com/recommend
```

Use this endpoint in your React frontend to fetch recommendations.

---

## 9. Update / Destroy

* **Update resources:** Modify `variables.tf` or `terraform.tfvars` and run:

```bash
terraform apply
```

* **Destroy resources:** Remove all deployed infrastructure:

```bash
terraform destroy
```

---
