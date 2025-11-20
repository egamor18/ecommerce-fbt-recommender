
---

# 🖥️ FBT Frontend — React App

This React app is a front-end interface for the “Frequently Bought Together” recommendation system powered by **Amazon Personalize**. Users can select a product and see top complementary products.

---

## 🔧 Configuration

The following constants are defined in `App.js` and should be updated according to your deployment:

| Variable           | Description                                                               |
| ------------------ | ------------------------------------------------------------------------- |
| `PRODUCTS_URL`     | URL to `products.json` (product metadata, hosted in S3 Frontend bucket)   |
| `IMAGE_BUCKET_URL` | S3 URL where product images are stored (public folder)                    |
| `RECOMMEND_API`    | API Gateway endpoint that triggers Lambda for Personalize recommendations |
| `IMAGE_WIDTH`      | Width of product/recommendation images displayed on the UI                |

Example in `App.js`:

```js
const PRODUCTS_URL = "http://gamor-fbt-webhost.s3-website.eu-central-1.amazonaws.com/products.json";
const IMAGE_BUCKET_URL = "https://gamor-fbt-webhost.s3.eu-central-1.amazonaws.com/images/";
const RECOMMEND_API = "https://nfcf8axrgg.execute-api.eu-central-1.amazonaws.com/recommend";
const IMAGE_WIDTH = 100;
```

---

## 🧩 Features

1. **Product Listing**

   * Loads product data from `products.json`.
   * Deduplicates entries.
   * Displays products in a scrollable horizontal row.

2. **Recommendation Display**

   * Fetches recommendations when a product is selected.
   * Calls the Lambda-backed API (`RECOMMEND_API`) for personalized FBT recommendations.
   * Displays recommended items in a separate horizontal row.
   * Handles loading states and API errors.

3. **Dynamic Images**

   * Loads images from S3 using `{itemId}.png`.
   * Falls back to `/placeholder.png` if image is missing.

---

## ⚙️ File Placement & Deployment

* All **product images** and **product catalog (`products.json`)** are placed in the **`public/` folder** of the React project.
* Executing:

```bash
npm run build
```

* Copies `public/` contents and other React build artifacts into the **`build/` folder**.

* This `build/` folder is what should be uploaded to the **S3 frontend hosting bucket**.

* S3 Bucket Structure Example:

```
s3://gamor-fbt-webhost/
 ├─ index.html
 ├─ static/         # React JS/CSS bundles
 ├─ products.json
 └─ images/*.png
```

---

## 🚀 Running Locally

1. Clone the repository:

```bash
git clone <repo-url>
cd <repo-folder>/frontend
```

2. Install dependencies:

```bash
npm install
```

3. Start the development server:

```bash
npm start
```

4. Access in browser:

```
http://localhost:3000
```

5. Ensure that `PRODUCTS_URL`, `IMAGE_BUCKET_URL`, and `RECOMMEND_API` point to your deployed S3 bucket and API Gateway.

---

## 📦 Building for Production

1. Run the build:

```bash
npm run build
```

2. Upload the **contents of the `build/` folder** to your S3 frontend hosting bucket.

3. Make sure **Static Website Hosting** is enabled on the bucket.

---

## ⚙️ Notes & Gotchas

* **CORS:** Ensure API Gateway allows cross-origin requests from your S3 frontend domain.

* **Images:** Use `{ITEM_ID}.png` naming to match `products.json`.

* **Training Bucket Separation:** The frontend bucket only serves UI and product metadata. Training data CSV remains in a separate **private training bucket** for Lambda and Personalize access.

---

## 🧪 Testing

Select a product → recommendations should appear below.

Console logs in development mode:

* `"📡 Fetching products..."` → products loaded
* `"✨ Fetching recommendations for:"` → API request made
* `"🧾 Recommendations:"` → API response received

---

