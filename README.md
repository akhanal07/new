echo "new line added again " >> sample.log

echo "WebSocket test $(date)" >> sample.log



uvicorn server:app --reload
