# FYP2
uvicorn main:app --host 0.0.0.0 --port 8000

# port cleaning
netstat -ano | findstr 11111
taskkill /PID <pid> /F