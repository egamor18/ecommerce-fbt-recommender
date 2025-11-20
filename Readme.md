

---

# 🧠 How I Built a Fully Functional “Frequently Bought Together” Recommendation System Using Amazon Personalize, Terraform, Lambda & API Gateway

## 🌟 The Business Problem (and Why It Matters)

E-commerce businesses live or die by how well they help customers discover relevant products. One of the simplest ways to increase conversions—without touching marketing budgets or redesigning the entire storefront—is to recommend items that naturally go together.

You’ve seen this everywhere:

> **“Frequently Bought Together”** — the classic recommendation pattern used by Amazon, Shopify, Etsy, and most major online stores.

### Why FBT recommendations work so well

* **Higher average order value (AOV)** — users add more items when relevant bundles appear.
* **Better customer experience** — shoppers find what they need without digging.
* **Retention uplift** — personalized suggestions feel like a smarter store.
* **Zero-cost improvement** — no ads, no discounts, just intelligent data use.

The big issue?
Most companies don’t have ML engineers to build this from scratch.

That’s exactly where **Amazon Personalize** comes in: fully managed, real-time recommendations with almost no ML expertise required.

---

## ✨ Solution Overview

My goal: build an end-to-end, production-ready “Frequently Bought Together” system using:

* **Amazon Personalize** → recommendation engine
* **Terraform** → infrastructure automation
* **Lambda + API Gateway** → backend inference API
* **React + S3** → front-end demo
* **Kaggle dataset** → realistic e-commerce interactions

The final solution goes from raw CSV → trained Personalize recommender → live HTTP API → interactive UI.

---

# 📐 Architecture Overview

Below is the exact architecture implemented in this project, with the correct roles for each S3 bucket.


### Figure 1: High-Level Architecture
![Figure 1: High-Level Architecture](./screenshots/Figure01_high_level_architecture.png)

### ✔️ What lives where?


| Component                  | Purpose                                        | S3 Bucket           |
| -------------------------- | ---------------------------------------------- | ------------------- |
| React Frontend             | UI layout, product display                     | **Frontend bucket** |
| `products.json`            | Product metadata used *only* by the frontend   | **Frontend bucket** |
| `interactions_cleaned.csv` | Training data for Amazon Personalize FBT model | **Training bucket** |


### ✔️ What Amazon Personalize uses

It **reads interactions.csv directly from the training bucket**.
No frontend interaction.
No Terraform support for training resources.
These components are created in the AWS Console.

---

# 1. Choosing the Use-Case & Dataset

I started with the classic high-impact use-case:

### ➤ **Frequently Bought Together (FBT)**

To get realistic customer behavior, I searched Kaggle and found a retail transaction dataset with:

* product IDs
* descriptions
* invoices
* timestamps
* quantities

Perfect ingredients for FBT modeling.

---

# 2. Amazon Personalize vs. Amazon Bedrock — Selecting the ML Engine

I compared both platforms:

| Feature          | Amazon Personalize | Amazon Bedrock                     |
| ---------------- | ------------------ | ---------------------------------- |
| Purpose          | Recommender engine | LLM platform                       |
| Best for FBT?    | ⭐⭐⭐⭐⭐              | ⭐                                  |
| Setup Difficulty | Low                | Medium                             |
| Input Data       | Structured (CSV)   | Unstructured text, images, vectors |

Because I needed a **recommender**, not a chatbot or embedding model,
**Amazon Personalize** was the clear match.

---

# 3. Understanding Schemas & Dataset Types

Amazon Personalize requires datasets to follow **strict schemas**, which define the type of each field and how it should be interpreted. For e-commerce recommendation systems, these schemas ensure that your interactions and item metadata are structured correctly so Personalize can learn meaningful patterns. Using the wrong format can cause import failures or inaccurate recommendations.

In this project, we focused primarily on the **Interactions Dataset**, which is required for all Personalize models.

---

### ✔️ **Interactions Dataset (Required)**

The Interactions Dataset tracks **user behavior on items**, such as purchases, views, or clicks. Each row represents a single interaction event. Personalize uses this data to understand co-purchase patterns, item popularity, and temporal trends.

Example schema used in this project:

```json
{
  "type": "record",
  "name": "Interactions",
  "namespace": "com.amazonaws.personalize.schema",
  "fields": [
    { "name": "USER_ID", "type": "string" },
    { "name": "ITEM_ID", "type": "string" },
    { "name": "TIMESTAMP", "type": "long" },
    { "name": "EVENT_TYPE", "type": "string" },
    { "name": "QUANTITY", "type": ["long", "null"] },
    { "name": "PRICE", "type": ["float", "null"] },
    { "name": "DESCRIPTION", "type": ["string", "null"] }
  ],
  "version": "1.0"
}
```

**Field breakdown:**

| Field         | Type             | Purpose                                                                                   |
| ------------- | ---------------- | ----------------------------------------------------------------------------------------- |
| `USER_ID`     | string           | Unique identifier for the user. Needed for tracking per-user interactions.                |
| `ITEM_ID`     | string           | Unique identifier for the item. Used to link interactions to products.                    |
| `TIMESTAMP`   | long             | Unix epoch timestamp of the interaction. Helps Personalize model temporal patterns.       |
| `EVENT_TYPE`  | string           | Type of interaction (e.g., `purchase`, `view`). Optional but recommended for richer data. |
| `QUANTITY`    | long, nullable   | Number of items involved in the interaction. Optional for modeling purchase volume.       |
| `PRICE`       | float, nullable  | Price at time of interaction. Optional, can help with value-weighted recommendations.     |
| `DESCRIPTION` | string, nullable | Human-readable description of the item. Optional, primarily used by the frontend UI.      |

> 💡 **Tip:** Even optional fields like `QUANTITY`, `PRICE`, and `DESCRIPTION` can improve recommendation quality or make it easier to display enriched data in the frontend.

---

### ✔️ **Items Dataset (Optional)**

Contains static product metadata, such as:

* Item name
* Category
* Brand
* Description

While not strictly required, including an Items Dataset allows Personalize to **enrich recommendations** and makes it easier to map recommended `ITEM_ID`s to human-readable names for the UI.

---

### ✔️ **Users Dataset (Optional)**

Stores additional attributes about users, such as:

* Age
* Location
* Membership tier

Optional user data allows **personalized recommendations** based on demographics or segments. For this project, we did not include a Users Dataset, since we relied on anonymous interactions.

---

### ⚡ Why schemas matter

* Personalize validates the dataset against the schema before training.
* All required fields must be present and correctly typed.
* Extra or missing columns can cause import failures or reduce model accuracy.

**AWS Reference:**

* [ECOMMERCE Interactions Dataset](https://docs.aws.amazon.com/personalize/latest/dg/ECOMMERCE-interactions-dataset.html)


---

# 4. Data Preparation

### ✔️ S3 Training Bucket

`s3://gamor-recommender-systems2`

Stores:
* The prepared dataset `interactions_cleaned.csv`


### ✔️ Jupyter/Colab Cleanup Steps

* removed nulls (missing data) since the missing data was very small
* adapted dataset to match the interactions schema
* saved the cleaned and adapted dataset as interactions_cleaned.csv 
* found top 50 frequently bought items and saved it as csv
* uploaded to S3

The exploration notebook + resulting dataset are included in the GitHub repo.

---

# 5. Creating the Personalize Pipeline

To understand the flow, I first built the Personalize pipeline **manually** in the AWS Console:

* Dataset group
* Schema
* Interactions dataset
* Dataset import job
* FBT recommender

These components **cannot be fully created using the standard Terraform AWS provider**.

Terraform only supports these via the **AWS Cloud Control (AWSCC) provider**, which has partial support and significant gaps (especially around dataset import jobs and recommenders).

Because of this, the most reliable setup is:

| Component                    | Created via     |
| ---------------------------- | --------------- |
| Lambda, API Gateway, S3, IAM | **Terraform**   |
| Personalize pipeline         | **AWS Console** |

This guarantees stability while still keeping the rest of the infrastructure reproducible.

---

# 6. Choosing the Recommender Type

Amazon Personalize includes several pre-built recommender types:

* Most Viewed
* Best Sellers
* Customers Who Viewed X Also Viewed
* Recommended For You
* **Frequently Bought Together** (chosen)

FBT is ideal because it analyzes co-purchase patterns and works well for retail datasets.

---

# 7. Lambda Backend

Lambda acts as a lightweight microservice:

1. Receives an item ID from the frontend
2. Calls `personalize-runtime:getRecommendations`
3. Enriches each result with a description from `items.csv`
4. Returns structured JSON to the UI

It needs permissions for:

* `personalize:GetRecommendations`
* `s3:GetObject` (for loading items.csv)
* CloudWatch logs

API Gateway directly triggers this Lambda.

---

# 8. API Gateway

Created an HTTP API with:

* `POST /recommend`
* Lambda proxy integration
* Full CORS enabled

Testing example:

```bash
curl -X POST https://<api-id>.execute-api.<region>.amazonaws.com/recommend \
  -H "Content-Type: application/json" \
  -d '{"itemId":"22423"}'
```

---

# 9. Frontend (React + S3)

The frontend is a simple, clean React application deployed using **S3 static website hosting**.
Another bucket enabled for webhosting was used for this: `s2//gamor-fbt-webhost`
* product cards
* recommendation grid
* item selection

### Product Images

Top 50 items were extracted using:

```python
items_df[['ITEM_ID', 'DESCRIPTION']].value_counts().head(50)
```

Images were:

* downloaded
* resized to 300×300
* named `{ITEM_ID}.png`

### `products.json`

This file is stored in the **Frontend hosting bucket**, not the training bucket, and is used only for UI display.

```json
[
  { "itemId": "22423", "description": "PAPER CRAFT LITTLE BIRDIE" },
  { "itemId": "85123A", "description": "CREAM HANGING HEART T-LIGHT HOLDER" }
]
```

Deployment:

```bash
npm run build
aws s3 sync build/ s3://gamor-fbt-webhost
```
A detailed document of the frontend logic is included in docs folder of the project.
---

# 10. 📊 Results & Demonstration

After deploying the full stack, the “Frequently Bought Together” system worked exactly as intended, showcasing the power of real-time recommendations.

### Real-Time Recommendations in Action

When a user selects a product—say, **“EGG CUP HENRIETA HEN PINK”**—here’s what happens:

1. The React frontend captures the selection and calls the Lambda backend via API Gateway.
2. Lambda queries Amazon Personalize, which returns **5 complementary items** based on historical co-purchase patterns.
3. The frontend instantly updates to show these recommended items in a neat, horizontal scrollable row.

Switching to another product triggers a new API call, returning a fresh set of FBT recommendations. This demonstrates the dynamic, real-time nature of the system.

### Handling Incomplete Data

Currently, only the **top 50 product images** are available in the frontend. For products without images, the UI gracefully falls back to a placeholder image. This ensures the interface remains visually consistent and fully functional, even with partial data.

### Key Observations

* **Top-K enforcement:** exactly 5 recommendations appear per selection (`top_k = 5`), matching the Personalize configuration.
* **Low latency:** recommendations appear almost instantly after clicking an item.
* **Intuitive UX:** users can explore different products, with the recommendation row updating dynamically without page reloads.

### Screenshots

* **Figure 04:** Selecting “EGG CUP HENRIETA HEN PINK” triggers a live FBT recommendation of 5 items.
* **Figure 05:** Selecting another product demonstrates a new set of recommended items in real-time.

### Figure 04: Selecting "EGG CUP HENRIETA HEN PINK" Triggers Recommendations
![Figure 04: Real-Time Recommendations](./screenshots/Figure04_recommendations_displayed_on_webpage.png)

---

### Figure 05: Selecting Another Product Shows Updated Recommendations
![Figure 05: Updated Recommendations](./screenshots/Figure05_recommendations_displayed_on_webpage.png)

Additional screenshots illustrating different products and their corresponding recommendations are included in the `screenshots` folder of the GitHub repo.

---

# 🚀 Future Improvements

Some next steps that naturally extend this project:

* Add Cognito for real user identity
* Use Amazon Bedrock for hybrid LLM + recommender approaches
* Add clickstream analytics (Kinesis)
* Add embeddings search for cold-start items
* Store user behavior in RDS for long-term analytics

---

# 📦 Source Code

Full project available on GitHub:
*(paste your repo link here)*

---

# 📚 Helpful AWS References

### 1. **Interactions Dataset**

Defines how user actions on products are tracked in Amazon Personalize (required dataset for e-commerce FBT modeling).

* AWS Docs: [ECOMMERCE Interactions Dataset](https://docs.aws.amazon.com/personalize/latest/dg/ECOMMERCE-interactions-dataset.html)
* Sample dataset used in this project: [Kaggle Online Retail Dataset](https://www.kaggle.com/datasets/vijayuv/onlineretail)

---

### 2. **Schemas**

Explains how to structure datasets so Amazon Personalize can consume them. Includes required fields, reserved keywords, and optional fields.

* AWS Docs: [Dataset Schemas](https://docs.aws.amazon.com/personalize/latest/dg/how-it-works-dataset-schema.html)

---

### 3. **Recommender Types**

Overview of built-in recommenders available in Amazon Personalize, including “Frequently Bought Together,” “Most Viewed,” “Best Sellers,” etc.

* AWS Docs: [Personalize Recommenders](https://docs.aws.amazon.com/personalize/latest/dg/recommenders.html)

---
