FROM python:3.12-slim

# Set environment variables to avoid python generating .pyc files
# and to ensure stdout is logged immediately
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies required for onnxruntime/compilation
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ libgomp1 && \
    rm -rf /var/lib/apt/lists/*

# Copy simply the requirements first to leverage Docker layer caching
COPY requirements.txt .

# Install python dependencies matching exactly the working local environment
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Run the build model script during the Docker build process!
# This bakes the optimized ONNX model directly into the image so it starts instantly on any machine
RUN python3 build_model.py

# Expose the API port
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
