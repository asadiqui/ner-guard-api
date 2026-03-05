# NER Guard API

This is a fast, highly optimized microservice API for processing raw user prompts, detecting sensitive data via NER and Regex, and returning a sanitized prompt ready for LLM consumption. 

The service runs entirely on CPU with significant latency optimizations via ONNX INT8 dynamic quantization.

## Fully Reproducible Build (Docker Recommended)
To run this API on any machine regardless of the host OS or local Python variations, use Docker. This setup automatically builds the optimized ONNX model during the container build process.

```bash
# 1. Build the image (Downloads model and quantizes to INT8 automatically)
docker build -t ner .

# 2. Run the application
docker run -p 8000:8000 ner
```
The API will then be available at `http://localhost:8000/sanitize`.

---

## Local Development Setup
If you want to run or modify the code natively without Docker:

### Prerequisites
- Python 3.10+
- Virtual Environment recommended

### 1. Installation
```bash
# Create and activate virtual env
python3 -m venv .venv
source .venv/bin/activate

# Install exact validated dependencies
pip install -r requirements.txt
```

### 2. Configuration
Optionally configure the `.env` file to set your model preferences.
- `BASE_MODEL_NAME`: The base Hugging Face model
- `MODEL_DIR`: The output directory for the quantized ONNX model
- `USE_HF_TOKEN`: Set to "true" if you're using a HuggingFace token (requires `HF_TOKEN` populated)

### 3. Running the API
The application features **Auto-Building**. You can simply start the API directly. If the optimized ONNX model doesn't exist yet, it will automatically download, convert, quantize, and clean up temporary files before launching the web server.
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```
*(Alternatively, you can pre-compile the weights by manually running `python3 build_model.py`)*

---

## Testing / Benchmarking
Use the built-in benchmark script to test CPU latency against a generated mix of 100 bilingual prompts (Arabic/French) tailored to structural Moroccan data (CINs, standard phones).
```bash
python3 latency_test.py
```
