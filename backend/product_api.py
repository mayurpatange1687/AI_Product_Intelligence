import requests

# External product API URL
API_URL = "https://dummyjson.com/products"


def get_products():

    """
    Retrieve all products from the external API.
    No local CSV or database is used.
    """

    try:

        print("Connecting to external product API...")

        response = requests.get(
            API_URL,
            params={"limit": 0},
            timeout=30
        )

        # Check whether the API request succeeded
        response.raise_for_status()

        # Convert JSON response into Python dictionary
        data = response.json()

        # Extract product information
        products = data.get("products", [])

        print("Successfully retrieved products!")

        return products

    except requests.exceptions.Timeout:
        print("Error: API request timed out.")
        return []

    except requests.exceptions.RequestException as error:
        print("API connection error:", error)
        return []

    except ValueError:
        print("Error: Invalid JSON response.")
        return []


def display_products(products):

    """
    Display product information in the terminal.
    """

    print("\n========== PRODUCT INFORMATION ==========")

    print("Total products retrieved:", len(products))

    for product in products[:10]:

        print("-----------------------------------")

        print("Product ID:", product.get("id"))
        print("Product Name:", product.get("title"))
        print("Category:", product.get("category"))
        print("Brand:", product.get("brand"))
        print("Price:", product.get("price"))
        print("Rating:", product.get("rating"))
        print("Stock:", product.get("stock"))
        print("Availability:", product.get("availabilityStatus"))


if __name__ == "__main__":

    products = get_products()

    if products:
        display_products(products)
    else:
        print("No products retrieved.")
