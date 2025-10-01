from typing import List, Optional, Literal, Union
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from homeharvest import scrape_property
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="HomeHarvest Scraper API")

# Allow cross-origin (so n8n or frontend can call it easily)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ListingType = Literal["for_rent", "for_sale", "sold", "pending"]
ReturnType  = Literal["pandas", "pydantic", "raw"]

class ScrapeParams(BaseModel):
    location: str = Field(..., description="Zip, city, 'City, ST', full address, county, etc.")
    listing_type: ListingType = "for_sale"
    property_type: Optional[List[str]] = None
    return_type: ReturnType = "raw"   # default 'pandas', but 'raw' is JSON-ready
    radius: Optional[float] = None
    past_days: Optional[int] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    mls_only: Optional[bool] = False
    foreclosure: Optional[bool] = False
    proxy: Optional[str] = None
    extra_property_data: Optional[bool] = False
    exclude_pending: Optional[bool] = False
    limit: Optional[int] = None
    pending_date: Optional[str] = None 

class ScrapeResponse(BaseModel):
    count: int
    data: Union[list, dict]

@app.get("/")
def root():
    return {
        "message": "HomeHarvest Scraper API", 
        "endpoints": {
            "health": "/healthz",
            "scrape": "/scrape (POST)"
        },
        "docs": "/docs"
    }

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.post("/scrape", response_model=ScrapeResponse)
def scrape(params: ScrapeParams):
    try:
        print(f"Scraping properties for location: {params.location}")
        result = scrape_property(
            location=params.location,
            listing_type=params.listing_type,
            property_type=params.property_type,
            return_type=params.return_type,
            radius=params.radius,
            past_days=params.past_days,
            date_from=params.date_from,
            date_to=params.date_to,
            mls_only=params.mls_only,
            foreclosure=params.foreclosure,
            proxy=params.proxy,
            extra_property_data=params.extra_property_data,
            exclude_pending=params.exclude_pending,
            limit=params.limit,
            pending_date=params.pending_date,
        )
        print(f"Scraping completed. Found {len(result) if hasattr(result, '__len__') else 1} results")
    except Exception as e:
        error_msg = str(e)
        print(f"Scraping error: {error_msg}")
        raise HTTPException(status_code=400, detail=error_msg)

    # Normalize result to JSON
    if hasattr(result, "to_dict"):  # pandas.DataFrame
        data = result.to_dict(orient="records")
    else:
        data = result  # raw / pydantic already serializable
    count = len(data) if isinstance(data, list) else 1
    return {"count": count, "data": data}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
