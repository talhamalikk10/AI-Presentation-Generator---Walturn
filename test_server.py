#!/usr/bin/env python3
"""
Simple test server to verify basic functionality
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn

app = FastAPI(title="Test Server")

@app.get("/")
def read_root():
    return {"message": "Test server is working!"}

@app.get("/test", response_class=HTMLResponse)
def test_page():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Page</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 600px; margin: 0 auto; text-align: center; }
            .success { color: green; font-size: 24px; }
            .button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 class="success">✅ Test Server Working!</h1>
            <p>If you can see this page, the basic server setup is working correctly.</p>
            <button class="button" onclick="testAPI()">Test API</button>
            <div id="result"></div>
        </div>
        
        <script>
            async function testAPI() {
                try {
                    const response = await fetch('/');
                    const data = await response.json();
                    document.getElementById('result').innerHTML = 
                        '<p style="color: green;">API Response: ' + data.message + '</p>';
                } catch (error) {
                    document.getElementById('result').innerHTML = 
                        '<p style="color: red;">API Error: ' + error.message + '</p>';
                }
            }
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    print("🚀 Starting test server...")
    print("📍 Access at: http://localhost:8000")
    print("📍 Test page: http://localhost:8000/test")
    uvicorn.run(app, host="0.0.0.0", port=8000)
