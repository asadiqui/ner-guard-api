from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, List
from transformers import pipeline, AutoTokenizer
from optimum.onnxruntime import ORTModelForTokenClassification
import re
import os
import sys
import subprocess
from dotenv import load_dotenv

load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="NER Sanitization API")

# Global variables for the model
MODEL_DIR = os.getenv("MODEL_DIR", "onnx_model")
ner_pipeline = None

@app.on_event("startup")
def load_model():
    """
    Load the quantized ONNX model into memory globally on startup.
    """
    global ner_pipeline
    
    # Check if MODEL_DIR exists, map auto-build if missing
    if not os.path.exists(MODEL_DIR):
        print(f"Model directory '{MODEL_DIR}' not found. Automatically triggering build process...")
        subprocess.run([sys.executable, "build_model.py"], check=True)

    # Token loading logic
    use_token = os.getenv("USE_HF_TOKEN", "false").lower() == "true"
    hf_token = os.getenv("HF_TOKEN", None) if use_token else None

    print(f"Loading Quantized ONNX NER model from '{MODEL_DIR}' into memory...")
    try:
        # Load the ONNX model and tokenizer using token configuration
        tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, token=hf_token)
        model = ORTModelForTokenClassification.from_pretrained(MODEL_DIR, token=hf_token)
        
        # aggregation_strategy="simple" helps merge sub-tokens into complete words
        ner_pipeline = pipeline("token-classification", model=model, tokenizer=tokenizer, aggregation_strategy="simple")
        print("ONNX Model loaded successfully.")
    except Exception as e:
        print(f"Error loading ONNX model: {e}")

# Expected JSON Payload Structures
class SanitizeRequest(BaseModel):
    prompt: str

class DetectedEntity(BaseModel):
    text: str
    label: str

class SanitizeResponse(BaseModel):
    sanitized_prompt: str
    entity_mapping: Dict[str, str]
    detected_entities: List[DetectedEntity]

@app.get("/health")
def health_check():
    """Health check endpoint to verify API and model status."""
    return {
        "status": "healthy", 
        "model_loaded": ner_pipeline is not None,
        "model_dir": MODEL_DIR
    }

@app.post("/sanitize", response_model=SanitizeResponse)
def sanitize_prompt(request: SanitizeRequest):
    prompt = request.prompt
    unique_entities = {}
    detected_entities_list = []
    
    # 1. NER Extraction (Contextual Entities)
    if ner_pipeline:
        ner_results = ner_pipeline(prompt)
        for ent in ner_results:
            # Model output uses 'entity_group' due to aggregation_strategy="simple"
            label = ent.get('entity_group', ent.get('entity', 'ENT'))
            # Standardize PER to PERSON for the placeholder requested format
            if label == 'PER':
                label = 'PERSON'
            
            word = ent.get('word', '').strip()
            # Add to tracking dict if valid length to avoid redundant matching
            if len(word) > 1 and word not in unique_entities:
                unique_entities[word] = label

    # 2. Regex Extraction (Structured Data - Numbers, IDs, Passports, Phones)
    # Moroccan Phones: Matches +212 or 0, followed by 5, 6, or 7, and 8 digits (ignoring spaces/dashes)
    phone_pattern = r'\b(?:\+212|0)[\s-]?[567](?:[\s-]?\d){8}\b'
    # Moroccan CINs: 1 or 2 uppercase letters followed by 4 to 6 digits
    id_pattern = r'\b[A-Z]{1,2}(?:[\s-]?\d){4,6}\b'
    
    for match in re.finditer(phone_pattern, prompt):
        val = match.group().strip()
        unique_entities[val] = 'PHONE'
            
    for match in re.finditer(id_pattern, prompt):
        val = match.group().strip()
        if val not in unique_entities:
            unique_entities[val] = 'ID'

    # 3. Organize, Map and Replace Placeholders
    # Sort descending by length so longer entities (e.g., "Anas Arbaoui") 
    # are replaced before shorter ones (e.g., "Anas") preventing partial replacements
    sorted_entities = sorted(unique_entities.keys(), key=len, reverse=True)
    
    sanitized_prompt = prompt
    entity_mapping = {}
    label_counters = {}
    
    for ent_text in sorted_entities:
        label = unique_entities[ent_text]
        
        # Calculate sequential placeholder naming (A, B, C, etc.)
        count = label_counters.get(label, 0)
        suffix = chr(65 + count) if count < 26 else str(count)
        placeholder = f"[{label}_{suffix}]"
        
        label_counters[label] = count + 1
        
        # Track for the response
        entity_mapping[ent_text] = placeholder
        detected_entities_list.append(DetectedEntity(text=ent_text, label=label))
        
        # Replace occurrences in text
        sanitized_prompt = sanitized_prompt.replace(ent_text, placeholder)

    return SanitizeResponse(
        sanitized_prompt=sanitized_prompt,
        entity_mapping=entity_mapping,
        detected_entities=detected_entities_list
    )

