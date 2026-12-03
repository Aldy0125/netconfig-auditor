from fastapi import FastAPI


app = FastAPI(
    title="NetConfig Auditor API",
    description="Network Configuration Auditing and Automation API",
    version="1.0.0",
)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "netconfig-auditor-api",
    }
