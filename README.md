# 🚀 Claim Embeddings with VoyageAI + MongoDB Atlas

This repository contains a simple Python utility to **generate vector embeddings** for insurance claims using **VoyageAI** and store them in **MongoDB Atlas**.

The program is designed to be called from an **AWS Lambda** or any other Python service.  
Typically, claims data flows in from **Confluent Cloud Kafka topics**, and for each claim, this utility:

1. Accepts claim details (`claimId`, `claimStatus`, `claimType`, `description`)
2. Uses **VoyageAI** to generate vector embeddings
3. Stores the embeddings and claim details in a **MongoDB Atlas** collection
4. Returns an acknowledgement JSON object

<br>

## 📦 Project Structure

```
.
├── a_claim_generateembedding_voyageai.py   # Main Python script
├── .env                                    # Environment variables
└── README.md
```

<br>

## ⚙️ Prerequisites

### 1. **Python Version**
- Python **3.9+** recommended (tested on 3.11)

### 2. **Dependencies**
```bash
pip install python-dotenv pymongo voyageai
```

Or use a `requirements.txt`:
```txt
python-dotenv>=1.0.1
pymongo>=4.8.0
voyageai>=0.1.0
```
```bash
pip install -r requirements.txt
```

### 3. Create a MongoDB cluster, database and collection and obtain a free VoyageAI API key

Cluster name: ClusterCFLT0
Database name: VoyageDemo
Collection name: claims_processed

Grab your connection string and update the network access to allow Internet access for testing

MongoDB -> Network Access -> 0.0.0.0/0

### 4. **Environment Variables**

Create a `.env` file in the same directory as the script:

```ini
VOYAGEAI_API_KEY=your-voyageai-api-key
VOYAGEAI_TEXT_EMBEDDING_MODEL=voyage-3-large
MONGODB_URI_STANDARD=mongodb+srv://<user>:<pass>@<cluster-url>/?retryWrites=true&w=majority
MONGODB_DATABASE=VoyageDemo
MONGODB_COLLECTION=claims_processed
```

<br>

## 🛠️ Usage

### **Option 1 — Directly Call the Python API** ✅ *(recommended)*

```python
from a_claim_generateembedding_voyageai import ClaimEmbedder

# Initialize
embedder = ClaimEmbedder()

# Process a claim
ack = embedder.process_claim(
    claimId="abc123",
    claimStatus="Approved",
    claimType="Collision",
    description="Rear-end accident at low speed, minor bumper damage, no injuries."
)

print(ack)
```

**Example Output**
```json
{
  "status": "ok",
  "action": "inserted",
  "claimId": "abc123",
  "matched_count": 0,
  "modified_count": 0,
  "upserted_id": "66ca1d3c000db86f4a3e9f91"
}
```

---

### **Option 2 — Run Locally from the Command Line**

For quick testing, you can run the script directly:

```bash
python a_claim_generateembedding_voyageai.py
```

By default, the script processes a **sample claim** defined in the `__main__` block.

<br>

## 🗄️ MongoDB Schema

Each claim document stored in MongoDB looks like this:

```json
{
  "claimId": "abc123",
  "claimStatus": "Approved",
  "claimType": "Collision",
  "description": "Rear-end accident at low speed, minor bumper damage, no injuries.",
  "embeddings": [0.0021, -0.0033, 0.0078, ...],
  "createdAt": "2025-08-26T14:02:00Z",
  "updatedAt": "2025-08-26T14:02:00Z"
}
```

<br>

## 🧪 Testing

You can simulate a claim by modifying the values in the `__main__` block of  
`a_claim_generateembedding_voyageai.py` and running:

```bash
python a_claim_generateembedding_voyageai.py
```

<br>

