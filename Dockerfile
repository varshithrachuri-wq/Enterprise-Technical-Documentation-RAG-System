# Use official slim Python 3.11 base image
FROM python:3.11-slim

# Set environment variables to optimize Python runtime inside docker
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Set working directory inside container
WORKDIR /app

# Install system dependencies needed for compiling certain wheel structures
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    software-properties-common \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements to leverage Docker cache layers
COPY requirements.txt .

# Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application files
COPY . .

# Create persistent storage directories inside the container
RUN mkdir -p data/db data/uploads data/vector_db

# Expose Streamlit default port
EXPOSE 8501

# Add container healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Define entrypoint to run the app
ENTRYPOINT ["streamlit", "run", "app.py"]
