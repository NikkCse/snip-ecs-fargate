# 1. Start from a small official Python image (the "base ingredients")
FROM python:3.12-slim

# 2. Work inside /app in the container
WORKDIR /app

# 3. Install libraries first (cached, so rebuilds are fast when only code changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy the app code
COPY . .

# 5. Don't run as root (security best practice)
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

# 6. Document the port and start the app with a production web server
EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "app:app"]
