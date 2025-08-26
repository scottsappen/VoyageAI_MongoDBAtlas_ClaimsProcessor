#!/usr/bin/env python3
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
import voyageai

# --- Logging -----------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# --- Helpers -----------------------------------------------------------------
def _load_env():
    # Force-read the .env next to this file, overriding any stale shell vars
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=env_path, override=True)

    required = [
        "VOYAGEAI_API_KEY",
        "VOYAGEAI_TEXT_EMBEDDING_MODEL",
        "MONGODB_URI_STANDARD",
        "MONGODB_DATABASE",
        "MONGODB_COLLECTION",
    ]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise RuntimeError(f"Missing required env vars: {', '.join(missing)}")

class ClaimEmbedder:
    """
    Encapsulates VoyageAI embedding + MongoDB persistence for a single claim.
    """

    def __init__(self):
        _load_env()

        # VoyageAI config (mirrors your original usage) 
        self.voyageai_api_key = os.getenv("VOYAGEAI_API_KEY")
        self.text_embedding_model = os.getenv("VOYAGEAI_TEXT_EMBEDDING_MODEL")
        self.voyage_client = voyageai.Client(api_key=self.voyageai_api_key)  # 

        # Mongo config & clients (as before) 
        self.mongo_uri = os.getenv("MONGODB_URI_STANDARD")
        self.db_name = os.getenv("MONGODB_DATABASE")
        self.collection_name = os.getenv("MONGODB_COLLECTION")

        self.mongo_client = MongoClient(self.mongo_uri)
        self.db = self.mongo_client[self.db_name]
        self.collection = self.db[self.collection_name]

        logger.info(f"Using MongoDB database={self.db_name}, collection={self.collection_name}")

    # --- Core steps -----------------------------------------------------------
    @staticmethod
    def _build_prompt(claimId: str, claimStatus: str, claimType: str, description: str) -> str:
        """
        Create the LLM/embedding input
        """
        return (
            f"claimId: {claimId}\n"
            f"claimStatus: {claimStatus}\n"
            f"claimType: {claimType}\n"
            f"description: {description}"
        )

    def _get_embeddings(self, text: str):
        """
        Get embeddings from VoyageAI
        """
        try:
            result = self.voyage_client.embed(
                text,
                model=self.text_embedding_model,
                input_type="document",
            )
            return result.embeddings[0]
        except Exception as e:
            logger.error(f"Error retrieving embeddings: {e}")
            return []

    def _upsert_claim_doc(self, claimId: str, claimStatus: str, claimType: str, description: str, embeddings):
        """
        Upsert into Mongo by claimId
        """
        doc = {
            "claimId": claimId,
            "claimStatus": claimStatus,
            "claimType": claimType,
            "description": description,
            "embeddings": embeddings,
            "updatedAt": datetime.utcnow(),
        }

        result = self.collection.update_one(
            {"claimId": claimId},
            {
                "$set": doc,
                "$setOnInsert": {"createdAt": datetime.utcnow()},
            },
            upsert=True,
        )
        # Mirror your prior inserted/updated logging semantics 
        if result.upserted_id:
            logger.info(f"Inserted claim {claimId}")
            action = "inserted"
        else:
            logger.info(f"Updated claim {claimId}")
            action = "updated"

        return {
            "status": "ok",
            "action": action,
            "claimId": claimId,
            "matched_count": result.matched_count,
            "modified_count": result.modified_count,
            "upserted_id": str(result.upserted_id) if result.upserted_id else None,
        }

    # --- Public API -----------------------------------------------------------
    def process_claim(self, claimId: str, claimStatus: str, claimType: str, description: str) -> dict:
        """
        End-to-end:
          - build prompt from inputs
          - get embeddings
          - upsert into Mongo
          - return an acknowledgement dict
        """
        prompt = self._build_prompt(claimId, claimStatus, claimType, description)
        embeddings = self._get_embeddings(prompt)

        if not embeddings:
            msg = f"Embeddings empty for claimId={claimId}"
            logger.warning(msg)
            return {"status": "error", "error": msg, "claimId": claimId}

        return self._upsert_claim_doc(claimId, claimStatus, claimType, description, embeddings)


# --- Example usage (optional CLI) --------------------------------------------
if __name__ == "__main__":
    # Simple demo call; replace values or wire to argparse if you want CLI usage
    embedder = ClaimEmbedder()
    ack = embedder.process_claim(
        claimId="demo-123",
        claimStatus="Pending",
        claimType="Collision",
        description="Rear-end accident at low speed, minor bumper damage, no injuries.",
    )
    print(json.dumps(ack, indent=2))
