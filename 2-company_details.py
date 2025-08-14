import json
import requests
import time
from typing import List, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class ElevatorCompanyDetails:
    def __init__(self, config_file: str = "config.json"):
        """Initialize the elevator company details finder using SerpAPI."""
        self.config = self.load_config(config_file)
        
        # Get API key from environment variable
        self.serpapi_key = os.getenv("SERPAPI_API_KEY")
        if not self.serpapi_key:
            raise ValueError("SERPAPI_API_KEY environment variable not set. Please check your .env file.")
            
        self.base_url = "https://serpapi.com/search"
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Config file {config_file} not found")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON in {config_file}")
    
    def load_apollo_results(self, country: str) -> List[Dict[str, Any]]:
        """Load Apollo.io results for a specific country."""
        filename = f"output/apollo_orgs_{country}_elevator_companies_simple.json"
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("organizations", [])
        except FileNotFoundError:
            print(f"❌ File not found: {filename}")
            print("Please run the first phase script (elevator_companies_finder_simple.py) first")
            return []
        except json.JSONDecodeError:
            print(f"❌ Invalid JSON in file: {filename}")
            return []
    
    def search_company_details(self, company_name: str, country: str) -> Dict[str, Any]:
        """Search for detailed company information and personnel using SerpAPI."""
        # Build comprehensive search query for personnel
        search_query = f"{company_name} CEO general manager executives directors management team {country} linkedin"
        
        params = {
            "q": search_query,
            "api_key": self.serpapi_key,
            "engine": "google",
            "num": 10,  # 10 results for comprehensive data
            "hl": "en"  # Language
        }
        
        try:
            print(f"    🔍 Searching: {company_name}")
            response = requests.get(self.base_url, params=params)
            
            if response.status_code == 429:
                print(f"    ⚠️  429 Error: Rate limit exceeded, waiting 60 seconds...")
                time.sleep(60)
                return self.search_company_details(company_name, country)  # Retry
            elif response.status_code == 403:
                print(f"    ❌ 403 Error: Access forbidden. Check your SerpAPI key.")
                return {}
            
            response.raise_for_status()
            data = response.json()
            
            # Check for error messages in response
            if "error" in data:
                print(f"    ❌ SerpAPI Error: {data['error']}")
                return {}
            
            # Extract relevant information
            organic_results = data.get("organic_results", [])
            knowledge_graph = data.get("knowledge_graph", {})
            
            # Combine organic results with knowledge graph
            company_details = {
                "company_name": company_name,
                "search_query": search_query,
                "knowledge_graph": knowledge_graph,
                "organic_results": organic_results[:3],  # Reduced to top 3 results for efficiency
                "total_results": data.get("search_information", {}).get("total_results", 0),
                "searched_at": datetime.now().isoformat()
            }
            
            print(f"    ✓ Found {len(organic_results)} results")
            return company_details
            
        except requests.exceptions.RequestException as e:
            print(f"    ❌ Error searching company details: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    print(f"    📝 Error details: {error_data}")
                except:
                    print(f"    📝 Response text: {e.response.text[:200]}")
            return {}
    
    def process_companies(self, companies: List[Dict[str, Any]], country: str, max_companies: int = None) -> List[Dict[str, Any]]:
        """Process companies and get detailed information."""
        if max_companies:
            companies = companies[:max_companies]
        
        print(f"\n🚀 Processing {len(companies)} companies for {country.upper()}")
        
        detailed_companies = []
        
        for i, company in enumerate(companies, 1):
            company_name = company.get("name", "Unknown")
            
            print(f"\n[{i}/{len(companies)}] Processing: {company_name}")
            
            # Get detailed information
            details = self.search_company_details(company_name, country)
            
            if details:
                # Merge Apollo data with SerpAPI details
                merged_data = {
                    "apollo_data": company,
                    "serpapi_details": details
                }
                detailed_companies.append(merged_data)
            
            # Add delay to respect API limits
            if i < len(companies):
                delay = 2  # 2 seconds between searches
                print(f"    ⏳ Waiting {delay} seconds...")
                time.sleep(delay)
        
        return detailed_companies
    
    def save_results(self, detailed_companies: List[Dict[str, Any]], country: str):
        """Save detailed company results to JSON file."""
        # Create output directory if it doesn't exist
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        filename = f"output/elevator_companies_{country}_detailed.json"
        
        # Prepare results data
        results = {
            "search_info": {
                "country": country.upper(),
                "total_companies": len(detailed_companies),
                "searched_at": datetime.now().isoformat(),
                "source": "serpapi"
            },
            "companies": detailed_companies
        }
        
        try:
            # Save to temporary file first, then rename to avoid corruption
            temp_file = filename + ".tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            os.replace(temp_file, filename)
            
            print(f"\n✅ Results saved to: {filename}")
            print(f"📊 Total companies with details: {len(detailed_companies)}")
            
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    def print_summary(self, detailed_companies: List[Dict[str, Any]], country: str):
        """Print a summary of the detailed search results."""
        print("\n" + "="*60)
        print("ELEVATOR COMPANIES DETAILED SEARCH SUMMARY")
        print("="*60)
        
        print(f"🔍 Search Criteria:")
        print(f"   - Country: {country.upper()}")
        print(f"   - Total companies processed: {len(detailed_companies)}")
        print(f"   - Source: SerpAPI")
        
        if detailed_companies:
            # Analyze results
            with_knowledge_graph = sum(1 for company in detailed_companies if company.get("serpapi_details", {}).get("knowledge_graph"))
            with_organic_results = sum(1 for company in detailed_companies if company.get("serpapi_details", {}).get("organic_results"))
            
            print(f"\n📊 Results Analysis:")
            print(f"   - With knowledge graph: {with_knowledge_graph} ({with_knowledge_graph/len(detailed_companies)*100:.1f}%)")
            print(f"   - With organic results: {with_organic_results} ({with_organic_results/len(detailed_companies)*100:.1f}%)")
            
            # Show sample companies with details
            print(f"\n🏢 Sample Companies with Details:")
            for i, company in enumerate(detailed_companies[:5], 1):
                apollo_data = company.get("apollo_data", {})
                serpapi_details = company.get("serpapi_details", {})
                knowledge_graph = serpapi_details.get("knowledge_graph", {})
                
                print(f"   {i}. {apollo_data.get('name', 'Unknown')}")
                print(f"      - Apollo Website: {apollo_data.get('website_url', 'N/A')}")
                print(f"      - Apollo LinkedIn: {apollo_data.get('linkedin_url', 'N/A')}")
                print(f"      - SerpAPI Title: {knowledge_graph.get('title', 'N/A')}")
                print(f"      - SerpAPI Description: {knowledge_graph.get('description', 'N/A')[:100]}...")
                print(f"      - Organic Results: {len(serpapi_details.get('organic_results', []))}")
                print()
        
        print("="*60)

def main():
    """Main function to get detailed company information using SerpAPI."""
    try:
        # Initialize finder
        finder = ElevatorCompanyDetails()
        
        # Countries to process
        countries = ["turkey", "poland"]
        
        print(f"🎯 SerpAPI Elevator Companies Detailed Search")
        print(f"📋 Processing {len(countries)} countries")
        print(f"💡 Using SerpAPI for detailed company information")
        
        # Process each country
        for i, country in enumerate(countries, 1):
            print(f"\n{'='*60}")
            print(f"🔍 COUNTRY {i}/{len(countries)}: {country.upper()}")
            print(f"{'='*60}")
            
            # Load Apollo.io results
            companies = finder.load_apollo_results(country)
            
            if not companies:
                print(f"❌ No companies found for {country.upper()}")
                continue
            
            print(f"📊 Loaded {len(companies)} companies from Apollo.io results")
            
            # Process first 2 companies from each country for testing
            detailed_companies = finder.process_companies(companies, country, max_companies=2)
            
            # Save results
            finder.save_results(detailed_companies, country)
            
            # Print summary
            finder.print_summary(detailed_companies, country)
            
            # Add delay between countries
            if i < len(countries):
                delay = 5  # 5 seconds between countries
                print(f"\n⏳ Waiting {delay} seconds before next country...")
                time.sleep(delay)
        
        print(f"\n✅ All detailed company searches completed!")
        print(f"📁 Check the output/ directory for results:")
        print(f"   - output/elevator_companies_turkey_detailed.json")
        print(f"   - output/elevator_companies_poland_detailed.json")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure to:")
        print("1. Set your SerpAPI key in config.json")
        print("2. Run the first phase script (elevator_companies_finder_simple.py) first")
        print("3. Check your internet connection")

if __name__ == "__main__":
    main()
