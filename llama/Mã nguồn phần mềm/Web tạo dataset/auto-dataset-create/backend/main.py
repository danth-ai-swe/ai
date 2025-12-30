from fastapi import FastAPI
from routers import step1Scans,step2Splits,step3Corrects,step5Formats,downloads

app = FastAPI()

# app.include_router(simples.router)
# app.include_router(users.router)
app.include_router(step1Scans.router)
app.include_router(step2Splits.router)
app.include_router(step3Corrects.router)
# app.include_router(step4Generates.router)
app.include_router(step5Formats.router)
app.include_router(downloads.router)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}