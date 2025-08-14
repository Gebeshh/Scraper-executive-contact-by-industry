import json
import requests
import time
from typing import List, Dict, Any
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class ElevatorCompaniesFinderSimple:
    def __init__(self, config_file: str = "config.json"):
        """Initialize the elevator companies finder for Apollo.io free plan."""
        self.config = self.load_config(config_file)
        
        # Get API key from environment variable
        self.api_key = os.getenv("APOLLO_API_KEY")
        if not self.api_key:
            raise ValueError("APOLLO_API_KEY environment variable not set. Please check your .env file.")
            
        self.base_url = self.config["apollo"]["base_url"]
        
        # Get search configurations from config
        self.search_configs = self.config.get("org_search", [])
        self.output_settings = self.config["output"]
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Config file {config_file} not found")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON in {config_file}")
    
    def search_organizations(self, search_config: Dict[str, Any], page: int = 1) -> Dict[str, Any]:
        """Search for elevator organizations using Apollo.io free plan endpoints."""
        url = f"{self.base_url}/organizations/search"
        
        headers = {
            "accept": "application/json",
            "Cache-Control": "no-cache",
            "Content-Type": "application/json",
            "x-api-key": self.api_key
        }
        
        # Build search parameters for free plan (using only supported filters)
        search_data = {
            "api_key": self.api_key,
            "page": page,
            "per_page": self.config["org_search_settings"].get("per_page", 25),
            "q_organization_name": " OR ".join(search_config.get("tags", [])),
            "organization_locations": [search_config.get("country", "").upper()]
        }
        
        try:
            print(f"🔍 Searching elevator organizations: Search='{search_config.get('name', 'Unnamed')}', Country='{search_config.get('country', '').upper()}', Page={page}")
            response = requests.post(url, headers=headers, json=search_data)
            
            # Handle specific error codes
            if response.status_code == 429:
                print(f"    ⚠️  429 Error: Rate limit exceeded, waiting 60 seconds...")
                time.sleep(60)
                return self.search_organizations(search_config, page)  # Retry
            elif response.status_code == 403:
                print(f"    ❌ 403 Error: Access forbidden. Check your API key.")
                return {"organizations": [], "pagination": {"total_entries": 0}}
            
            response.raise_for_status()
            
            data = response.json()
            
            # Print search results summary
            org_count = len(data.get("organizations", []))
            total_entries = data.get("pagination", {}).get("total_entries", 0)
            print(f"    ✓ Found {org_count} organizations (Total: {total_entries})")
            
            return data
            
        except requests.exceptions.RequestException as e:
            print(f"    ❌ Error searching organizations: {e}")
            return {"organizations": [], "pagination": {"total_entries": 0}}
    
    def search_all_pages(self, search_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search all pages for elevator organizations."""
        all_organizations = []
        page = 1
        max_pages = self.config["org_search_settings"].get("max_pages", 10)
        
        print(f"\n🚀 Starting elevator organization search for '{search_config.get('name', 'Unnamed')}' in {search_config.get('country', '').upper()}")
        print(f"📄 Will search up to {max_pages} pages")
        
        while page <= max_pages:
            print(f"\n📄 Processing page {page}/{max_pages}...")
            
            # Search current page
            data = self.search_organizations(search_config, page)
            
            # Extract organizations from response
            organizations = data.get("organizations", [])
            if not organizations:
                print(f"    ⚠️  No more organizations found on page {page}")
                break
            
            # Add organizations to results (no enrichment needed)
            all_organizations.extend(organizations)
            print(f"    ✓ Added {len(organizations)} organizations (Total: {len(all_organizations)})")
            
            # Check if we've reached the end
            pagination = data.get("pagination", {})
            total_pages = pagination.get("total_pages", 1)
            
            if page >= total_pages:
                print(f"    ✅ Reached last page ({total_pages})")
                break
            
            # Move to next page
            page += 1
            
            # Add delay to respect API limits
            if page <= max_pages:
                delay = search_config.get("delay_between_pages", 1)
                print(f"    ⏳ Waiting {delay} second(s) before next page...")
                time.sleep(delay)
        
        return all_organizations
    
    def save_results(self, organizations: List[Dict[str, Any]], search_config: Dict[str, Any]):
        """Save search results to JSON file."""
        # Create output directory if it doesn't exist
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Generate filename from config
        name = search_config.get("name", "unnamed_search").lower().replace(" ", "_")
        
        filename = f"output/apollo_orgs_{name}_simple.json"
        
        # Prepare results data
        results = {
            "search_info": {
                "name": name,
                "industry": "elevator",
                "country": search_config.get("country", ""),
                "description": search_config.get("description", ""),
                "searched_at": datetime.now().isoformat(),
                "total_organizations": len(organizations),
                "plan": "free",
                "enriched": False
            },
            "search_settings": search_config,
            "organizations": organizations
        }
        
        try:
            # Save to temporary file first, then rename to avoid corruption
            temp_file = filename + ".tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            os.replace(temp_file, filename)
            
            print(f"\n✅ Results saved to: {filename}")
            print(f"📊 Total elevator companies found: {len(organizations)}")
            
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    def print_summary(self, organizations: List[Dict[str, Any]], search_config: Dict[str, Any]):
        """Print a summary of the search results."""
        print("\n" + "="*60)
        print("ELEVATOR COMPANIES SEARCH SUMMARY (SIMPLE)")
        print("="*60)
        
        print(f"🔍 Search Criteria:")
        print(f"   - Name: {search_config.get('name', 'N/A')}")
        print(f"   - Country: {search_config.get('country', 'N/A').upper()}")
        print(f"   - Tags: {', '.join(search_config.get('tags', []))}")
        print(f"   - Total elevator companies found: {len(organizations)}")
        
        if organizations:
            # Analyze results
            with_website = sum(1 for org in organizations if org.get("website_url"))
            with_linkedin = sum(1 for org in organizations if org.get("linkedin_url"))
            with_phone = sum(1 for org in organizations if org.get("primary_phone"))
            
            print(f"\n📊 Company Details:")
            print(f"   - With website: {with_website} ({with_website/len(organizations)*100:.1f}%)")
            print(f"   - With LinkedIn: {with_linkedin} ({with_linkedin/len(organizations)*100:.1f}%)")
            print(f"   - With phone: {with_phone} ({with_phone/len(organizations)*100:.1f}%)")
            
            # Show sample companies
            print(f"\n🏢 Sample Elevator Companies:")
            for i, org in enumerate(organizations[:10], 1):
                print(f"   {i}. {org.get('name', 'Unknown')}")
                print(f"      - Website: {org.get('website_url', 'N/A')}")
                print(f"      - LinkedIn: {org.get('linkedin_url', 'N/A')}")
                print(f"      - Phone: {org.get('primary_phone', {}).get('number', 'N/A')}")
                print(f"      - Employees: {org.get('estimated_num_employees', 'N/A')}")
                print(f"      - Revenue: {org.get('annual_revenue', 'N/A')}")
                print()
        
        print("="*60)

def main():
    """Main function to search for elevator companies using free plan."""
    try:
        # Initialize finder
        finder = ElevatorCompaniesFinderSimple()
        
        # Get search configurations from config
        search_configs = finder.search_configs
        
        if not search_configs:
            print("❌ Error: Please configure 'org_search' array in config.json")
            return
        
        print(f"🎯 Apollo.io Elevator Companies Search (SIMPLE)")
        print(f"📋 Found {len(search_configs)} search configurations")
        print(f"💡 Using available free plan endpoint: /organizations/search")
        print(f"⚠️  No enrichment - just company names and basic info")
        
        # Process each search configuration
        for i, search_config in enumerate(search_configs, 1):
            print(f"\n{'='*60}")
            print(f"🔍 SEARCH {i}/{len(search_configs)}: {search_config.get('name', 'Unnamed')}")
            print(f"{'='*60}")
            
            # Search for organizations
            organizations = finder.search_all_pages(search_config)
            
            # Save results
            finder.save_results(organizations, search_config)
            
            # Print summary
            finder.print_summary(organizations, search_config)
            
            # Add delay between searches to respect API limits
            if i < len(search_configs):
                delay = 2  # 2 seconds between different searches
                print(f"\n⏳ Waiting {delay} seconds before next search...")
                time.sleep(delay)
        
        print(f"\n✅ All elevator company searches completed!")
        print(f"📁 Check the output/ directory for results:")
        print(f"   - output/apollo_orgs_turkey_elevator_companies_simple.json")
        print(f"   - output/apollo_orgs_poland_elevator_companies_simple.json")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure to:")
        print("1. Set your Apollo.io API key in config.json")
        print("2. Configure 'org_search' array in config.json")
        print("3. Check your internet connection")

if __name__ == "__main__":
    main()
