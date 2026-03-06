# Use a Python image that already has Playwright dependencies
FROM mcr.microsoft.com/playwright/python:v1.41.0-jammy

# Set the work directory inside the container
WORKDIR /app

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# IMPORTANT: Install the actual browsers for scraping
RUN playwright install chromium --with-deps

# Copy all your project files into the container
COPY . .

# Create required runtime directories with proper permissions
RUN mkdir -p /app/logs /app/data && chmod 755 /app/logs /app/data

# Tell the container to run your FastAPI app
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]