from fastapi import FastAPI

app = FastAPI(title="Eris API")

@app.get("/health")
def health():
    return {"status": "ok"}
