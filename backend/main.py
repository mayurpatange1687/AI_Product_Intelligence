
from fastapi import FastAPI, HTTPException, Query

from backend.product_api import get_products
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field
from backend.ai_agent import answer_product_question
from fastapi.responses import FileResponse
from pathlib import Path

# Create FastAPI application
app = FastAPI(
    title="AI Product Intelligence API",
    description="Backend API for product search, analysis and comparison",
    version="1.0.0"
)


# ---------------------------------
# 1. Home endpoint
# ---------------------------------


@app.get("/")
def serve_dashboard():

    frontend_file = (
        Path(__file__).resolve().parent.parent
        / "frontend"
        / "index.html"
    )

    return FileResponse(frontend_file)


# ---------------------------------
# 2. Health check endpoint
# ---------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "Healthy",
        "application": "AI Product Intelligence"
    }


# ---------------------------------
# 3. Get all products
# ---------------------------------

@app.get("/products")
def get_all_products(

    search: str = "",
    category: str = "",
    min_price: float = 0,
    max_price: float = 1000000,
    min_rating: float = 0,
    limit: int = Query(default=50, ge=1, le=200)

):

    products = get_products()

    if not products:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve products from external API"
        )

    filtered_products = []

    for product in products:

        # Search product name, brand and description
        search_text = (
            product.get("title", "") + " " +
            product.get("brand", "") + " " +
            product.get("description", "")
        ).lower()

        if search.lower() not in search_text:
            continue

        # Filter category
        if category and product.get("category", "").lower() != category.lower():
            continue

        # Filter price
        price = float(product.get("price", 0))

        if price < min_price or price > max_price:
            continue

        # Filter rating
        rating = float(product.get("rating", 0))

        if rating < min_rating:
            continue

        filtered_products.append(product)

    return {
        "total_products_from_api": len(products),
        "matching_products": len(filtered_products),
        "products": filtered_products[:limit]
    }


# ---------------------------------
# 4. Compare products
# ---------------------------------

@app.get("/products/compare")
def compare_products(

    ids: list[int] = Query(...)

):

    if len(ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least two product IDs"
        )

    if len(ids) != len(set(ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate product IDs are not allowed"
        )

    products = get_products()

    product_lookup = {
        product["id"]: product
        for product in products
    }

    missing_ids = [
        product_id
        for product_id in ids
        if product_id not in product_lookup
    ]

    if missing_ids:
        raise HTTPException(
            status_code=404,
            detail=f"Products not found: {missing_ids}"
        )

    selected_products = [
        product_lookup[product_id]
        for product_id in ids
    ]

    return {
        "comparison_count": len(selected_products),
        "products": selected_products
    }

# ---------------------------------
# 5. Get product by ID
# ---------------------------------

@app.get("/products/{product_id}")
def get_product_by_id(product_id: int):

    products = get_products()

    for product in products:

        if product.get("id") == product_id:
            return product

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )


# ---------------------------------
# 6. Get product categories
# ---------------------------------

@app.get("/categories")
def get_categories():

    products = get_products()

    if not products:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve product categories"
        )

    categories = sorted(
        set(
            product.get("category")
            for product in products
            if product.get("category")
        )
    )

    return {
        "total_categories": len(categories),
        "categories": categories
    }


# ---------------------------------
# 7. AI Product Intelligence
# ---------------------------------


class AIQuestion(BaseModel):

    question: str = Field(
        ...,
        min_length=3,
        max_length=1000
    )

    selected_product_ids: list[int] = Field(
        default_factory=list,
        max_length=5
    )




@app.post("/ask-ai")
def ask_ai(request: AIQuestion):

    try:

        # Validate selected product IDs
        if any(product_id <= 0 for product_id in request.selected_product_ids):
            raise HTTPException(
                status_code=400,
                detail="Product IDs must be positive integers."
            )

        if len(request.selected_product_ids) != len(
            set(request.selected_product_ids)
        ):
            raise HTTPException(
                status_code=400,
                detail="Duplicate product IDs are not allowed."
            )

        result = answer_product_question(
    request.question,
    request.selected_product_ids
)

        return result

    except HTTPException:
        raise

    except RuntimeError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:

        import logging
        logging.exception("AI product question failed")

        raise HTTPException(
            status_code=502,
            detail="AI service request failed. Check the server logs."
        )



# Serve the frontend dashboard
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/dashboard",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="dashboard"
)
