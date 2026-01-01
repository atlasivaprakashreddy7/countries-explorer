from flask import Flask, render_template, jsonify, request
import requests

import math

app = Flask(__name__)

# Constants
API_URL = "https://restcountries.com/v3.1"
ROWS_PER_PAGE = 15

def fetch_data(endpoint):
    """Helper function to fetch data from the API with error handling."""
    try:
        response = requests.get(f"{API_URL}/{endpoint}")
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"API Error: {e}")
        return []

@app.route('/')
def index():
    """Render the landing page."""
    return render_template('index.html')

@app.route('/countries')
def countries_page():
    """Render the view all countries page with SSR."""
    # Get query parameters
    search_query = request.args.get('search', '').lower()
    region_filter = request.args.get('region', '')
    page = int(request.args.get('page', 1))

    # Fetch all data (optimization: cache this in production)
    all_countries = fetch_data("all?fields=name,flags,region,capital,population,currencies,languages,subregion,cca2,cca3")
    
    # Sort alphabetically
    all_countries.sort(key=lambda x: x.get('name', {}).get('common', ''))

    # Filter data
    filtered_countries = []
    for country in all_countries:
        # Search Filter
        name = country.get('name', {}).get('common', '').lower()
        capitals = [c.lower() for c in country.get('capital', [])]
        cca2 = country.get('cca2', '').lower()
        cca3 = country.get('cca3', '').lower()
        
        matches_search = (
            search_query in name or 
            any(search_query in c for c in capitals) or 
            search_query == cca2 or 
            search_query == cca3
        )

        # Region Filter
        region = country.get('region', '')
        matches_region = not region_filter or region == region_filter

        if matches_search and matches_region:
            filtered_countries.append(country)

    # Pagination
    total_countries = len(filtered_countries)
    total_pages = math.ceil(total_countries / ROWS_PER_PAGE)
    
    # Ensure page is within valid range
    page = max(1, min(page, total_pages)) if total_pages > 0 else 1
    
    start_idx = (page - 1) * ROWS_PER_PAGE
    end_idx = start_idx + ROWS_PER_PAGE
    paginated_countries = filtered_countries[start_idx:end_idx]

    return render_template(
        'countries.html',
        countries=paginated_countries,
        current_page=page,
        total_pages=total_pages,
        search_query=search_query,
        region_filter=region_filter
    )

@app.route('/country/<name>')
def country_details(name):
    """Render the country details page."""
    data = fetch_data(f"name/{name}?fullText=true")
    if data:
        country = data[0]
        return render_template('details.html', country=country)
    return render_template('countries.html', error="Country not found"), 404

# API endpoints removed as they are no longer needed for SSR, 
# but could be kept if making a hybrid app. For now, removing to clean up.

if __name__ == '__main__':
    app.run(debug=True)