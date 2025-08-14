import json
import requests
import time
from typing import List, Dict, Any
from datetime import datetime
import os
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class ExecutiveInfo(BaseModel):
    """Pydantic model for executive information."""
    name: str = Field(description="Full name of the executive")
    title: str = Field(description="Job title or position (CEO, CTO, CFO, etc.)")
    company: str = Field(description="Company name")
    location: str = Field(description="Location (city, country) where they work")
    linkedin_url: str = Field(description="LinkedIn profile URL if found")
    email: str = Field(description="Email address if found")
    phone: str = Field(description="Phone number if found")

class ElevatorExecutivesFinder:
    def __init__(self, config_file: str = "config.json"):
        """Initialize the elevator executives finder using OpenRouter API."""
        self.config = self.load_config(config_file)
        
        # Get API key from environment variable
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable not set. Please check your .env file.")
            
        self.openrouter_url = "https://openrouter.ai/api/v1/chat/completions"
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Config file {config_file} not found")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON in {config_file}")
    
    def load_detailed_results(self, country: str) -> List[Dict[str, Any]]:
        """Load detailed company results for a specific country."""
        filename = f"output/elevator_companies_{country}_detailed.json"
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("companies", [])
        except FileNotFoundError:
            print(f"❌ File not found: {filename}")
            print("Please run the second phase script (2-company_details.py) first")
            return []
        except json.JSONDecodeError:
            print(f"❌ Invalid JSON in file: {filename}")
            return []
    
    def find_executives_for_company(self, company_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find executives for a specific company using OpenRouter API."""
        apollo_data = company_data.get("apollo_data", {})
        serpapi_details = company_data.get("serpapi_details", {})
        
        company_name = apollo_data.get("name", "Unknown")
        website = apollo_data.get("website_url", "")
        linkedin = apollo_data.get("linkedin_url", "")
        
        # Build context from SerpAPI data
        organic_results = serpapi_details.get("organic_results", [])
        knowledge_graph = serpapi_details.get("knowledge_graph", {})
        
        # Create context string from search results
        context_parts = []
        
        # Add knowledge graph info
        if knowledge_graph:
            context_parts.append(f"Company Overview: {knowledge_graph.get('title', '')}")
            if knowledge_graph.get('description'):
                context_parts.append(f"Description: {knowledge_graph.get('description')}")
        
        # Add organic search results - use all 10 results for more context
        for i, result in enumerate(organic_results[:10], 1):
            context_parts.append(f"Search Result {i}:")
            context_parts.append(f"  Title: {result.get('title', '')}")
            context_parts.append(f"  Snippet: {result.get('snippet', '')}")
            context_parts.append(f"  Link: {result.get('link', '')}")
            
            # Add sitelinks if available
            sitelinks = result.get('sitelinks', {}).get('inline', [])
            if sitelinks:
                context_parts.append(f"  Additional Links:")
                for link in sitelinks[:3]:  # Top 3 sitelinks
                    context_parts.append(f"    - {link.get('title', '')}: {link.get('link', '')}")
        
        context = "\n".join(context_parts)
        
        # Print what we're sending to the LLM for debugging
        print(f"\n    📤 Data being sent to LLM for {company_name}:")
        print(f"    {'='*50}")
        print(f"    Company: {company_name}")
        print(f"    Website: {website}")
        print(f"    LinkedIn: {linkedin}")
        print(f"    Context length: {len(context)} characters")
        print(f"    First 500 chars of context:")
        print(f"    {context[:500]}...")
        print(f"    {'='*50}")
        
        system_prompt = """You are an expert at finding CEOs, C-level executives, and key managers from company information and search results.

Your task is to identify and extract information about key personnel from the provided company data.

CRITICAL RULES:
1. Look VERY carefully through ALL search results, snippets, and links
2. Focus on C-level positions: CEO, CTO, CFO, COO, CMO, CRO, CHRO, etc.
3. Include senior executives: President, Vice President, Director, General Manager, etc.
4. Include department managers: Sales Manager, Marketing Manager, Operations Manager, HR Manager, IT Manager, Finance Manager, Production Manager, Quality Manager, etc.
5. Include functional managers: Project Manager, Business Development Manager, Customer Service Manager, etc.
6. If you find ANY mention of personnel, extract it - be more aggressive in finding people
7. Use exact names and titles as they appear in the data
8. If information is missing or unclear, use "Unknown" or "Not specified"
9. Extract LinkedIn URLs if mentioned in the search results
10. Extract email addresses if mentioned
11. Extract phone numbers if mentioned
12. For location, use the company's location or the person's location if specified
13. Pay special attention to company websites, LinkedIn pages, news articles, and contact pages
14. Look for names in contact information, about us pages, team pages, etc.
15. Extract real names, not generic phrases like "about the" or "such as"

IMPORTANT: You MUST return results in this EXACT format for each person found:

Executive: [Full Name]
Role: [Job Title/Position]
Company: [Company Name]
Location: [Location if found]
LinkedIn: [LinkedIn URL if found]
Email: [Email if found]
Phone: [Phone if found]

If no personnel are found, return: "No personnel found"

Be thorough and extract any personnel information you can find in the data."""

        user_prompt = f"""Please find all CEOs, C-level executives, and key managers for this company:

COMPANY: {company_name}
WEBSITE: {website}
LINKEDIN: {linkedin}

SEARCH RESULTS AND COMPANY DATA:
{context}

Search through ALL the data very carefully. Look for:
- Names in contact information
- Names in about us pages
- Names in team pages
- Names in news articles
- Names in LinkedIn profiles
- Names in company directories
- Names in press releases

Include:
- C-level executives (CEO, CTO, CFO, COO, CMO, etc.)
- Senior executives (President, Vice President, Director, General Manager)
- Department managers (Sales, Marketing, Operations, HR, IT, Finance, Production, Quality)
- Functional managers (Project, Business Development, Customer Service)

Return results in the EXACT format specified in the system prompt."""

        try:
            headers = {
                "Authorization": f"Bearer {self.openrouter_api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/your-repo",
                "X-Title": "Elevator Executives Finder"
            }
            
            data = {
                "model": "google/gemini-2.5-flash-lite",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0,
                "max_tokens": 1500  # Increased for more detailed responses
            }
            
            response = requests.post(self.openrouter_url, headers=headers, json=data)
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            # Print raw LLM response for debugging
            print(f"\n    🔍 Raw LLM Response for {company_name}:")
            print(f"    {'='*50}")
            print(content)
            print(f"    {'='*50}")
            
            # Parse the response to extract executives
            executives = self.parse_executives_from_response(content, company_name)
            
            return executives
            
        except Exception as e:
            print(f"    ❌ Error finding executives: {e}")
            return []
    
    def parse_executives_from_response(self, content: str, company_name: str) -> List[Dict[str, Any]]:
        """Parse executives from LLM response."""
        executives = []
        
        try:
            # Check if no personnel found
            if "no personnel found" in content.lower():
                return []
            
            # Try to extract structured data from the response
            lines = content.strip().split('\n')
            current_executive = {}
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Look for the new structured format
                if line.lower().startswith('executive:'):
                    # If we have a previous executive, save it
                    if current_executive and current_executive.get('name'):
                        executives.append(current_executive)
                        current_executive = {}
                    
                    # Extract name
                    name = line.split(':', 1)[1].strip()
                    current_executive['name'] = name
                    current_executive['company'] = company_name
                    current_executive['location'] = 'Unknown'
                    current_executive['linkedin_url'] = ''
                    current_executive['email'] = ''
                    current_executive['phone'] = ''
                
                elif line.lower().startswith('role:'):
                    title = line.split(':', 1)[1].strip()
                    current_executive['title'] = title
                
                elif line.lower().startswith('location:'):
                    location = line.split(':', 1)[1].strip()
                    current_executive['location'] = location
                
                elif line.lower().startswith('linkedin:'):
                    linkedin = line.split(':', 1)[1].strip()
                    current_executive['linkedin_url'] = linkedin
                
                elif line.lower().startswith('email:'):
                    email = line.split(':', 1)[1].strip()
                    current_executive['email'] = email
                
                elif line.lower().startswith('phone:'):
                    phone = line.split(':', 1)[1].strip()
                    current_executive['phone'] = phone
            
            # Add the last executive if exists
            if current_executive and current_executive.get('name'):
                executives.append(current_executive)
            
            # If no structured data found, try to extract from text
            if not executives:
                executives = self.extract_executives_from_text(content, company_name)
            
            return executives
            
        except Exception as e:
            print(f"    ⚠️  Error parsing executives: {e}")
            return []
    
    def extract_executives_from_text(self, content: str, company_name: str) -> List[Dict[str, Any]]:
        """Extract executives from unstructured text."""
        executives = []
        
        # Look for common executive patterns
        import re
        
        # Patterns for finding personnel
        patterns = [
            r'(\w+\s+\w+)\s+(CEO|CTO|CFO|COO|CMO|CRO|CHRO|President|Vice President|Director|General Manager|Sales Manager|Marketing Manager|Operations Manager|HR Manager|IT Manager|Finance Manager|Production Manager|Quality Manager|Project Manager|Business Development Manager|Customer Service Manager|Head of|Lead)',
            r'(CEO|CTO|CFO|COO|CMO|CRO|CHRO|President|Vice President|Director|General Manager|Sales Manager|Marketing Manager|Operations Manager|HR Manager|IT Manager|Finance Manager|Production Manager|Quality Manager|Project Manager|Business Development Manager|Customer Service Manager|Head of|Lead)\s+(\w+\s+\w+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                if len(match) == 2:
                    name, title = match
                    executives.append({
                        'name': name.strip(),
                        'title': title.strip(),
                        'company': company_name,
                        'location': 'Unknown',
                        'linkedin_url': '',
                        'email': '',
                        'phone': ''
                    })
        
        return executives
    
    def process_companies(self, companies: List[Dict[str, Any]], country: str, max_companies: int = None) -> List[Dict[str, Any]]:
        """Process companies and find executives."""
        if max_companies:
            companies = companies[:max_companies]
        
        print(f"\n🚀 Processing {len(companies)} companies for {country.upper()}")
        
        all_executives = []
        
        for i, company in enumerate(companies, 1):
            company_name = company.get("apollo_data", {}).get("name", "Unknown")
            
            print(f"\n[{i}/{len(companies)}] Finding key personnel for: {company_name}")
            
            # Find personnel for this company
            executives = self.find_executives_for_company(company)
            
            if executives:
                print(f"    ✓ Found {len(executives)} key personnel")
                for exec_info in executives:
                    print(f"      - {exec_info.get('name', 'Unknown')} ({exec_info.get('title', 'Unknown')})")
                
                # Add company context to each personnel
                for exec_info in executives:
                    exec_info['company_data'] = {
                        'name': company_name,
                        'website': company.get("apollo_data", {}).get("website_url", ""),
                        'linkedin': company.get("apollo_data", {}).get("linkedin_url", ""),
                        'country': country
                    }
                
                all_executives.extend(executives)
            else:
                print(f"    ⚠️  No key personnel found")
            
            # Add delay to respect API limits
            if i < len(companies):
                delay = 3  # 3 seconds between companies
                print(f"    ⏳ Waiting {delay} seconds...")
                time.sleep(delay)
        
        return all_executives
    
    def save_results(self, executives: List[Dict[str, Any]], country: str):
        """Save executive results to JSON file."""
        # Create output directory if it doesn't exist
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        filename = f"output/elevator_executives_{country}.json"
        
        # Prepare results data
        results = {
            "search_info": {
                "country": country.upper(),
                "total_executives": len(executives),
                "searched_at": datetime.now().isoformat(),
                "source": "openrouter_gemini"
            },
            "executives": executives
        }
        
        try:
            # Save to temporary file first, then rename to avoid corruption
            temp_file = filename + ".tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            os.replace(temp_file, filename)
            
            print(f"\n✅ Results saved to: {filename}")
            print(f"📊 Total executives found: {len(executives)}")
            
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    def print_summary(self, executives: List[Dict[str, Any]], country: str):
        """Print a summary of the executive search results."""
        print("\n" + "="*60)
        print("ELEVATOR EXECUTIVES SEARCH SUMMARY")
        print("="*60)
        
        print(f"🔍 Search Criteria:")
        print(f"   - Country: {country.upper()}")
        print(f"   - Total executives found: {len(executives)}")
        print(f"   - Source: OpenRouter Gemini 2.5 Flash Lite")
        
        if executives:
            # Analyze results
            unique_companies = len(set(exec.get('company', '') for exec in executives))
            titles = [exec.get('title', '') for exec in executives]
            title_counts = {}
            for title in titles:
                title_counts[title] = title_counts.get(title, 0) + 1
            
            print(f"\n📊 Results Analysis:")
            print(f"   - Unique companies: {unique_companies}")
            print(f"   - Average executives per company: {len(executives)/unique_companies:.1f}")
            
            print(f"\n👔 Executive Titles Found:")
            for title, count in sorted(title_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"   - {title}: {count}")
            
            # Show sample executives
            print(f"\n👤 Sample Executives:")
            for i, exec_info in enumerate(executives[:10], 1):
                print(f"   {i}. {exec_info.get('name', 'Unknown')}")
                print(f"      - Title: {exec_info.get('title', 'Unknown')}")
                print(f"      - Company: {exec_info.get('company', 'Unknown')}")
                print(f"      - Location: {exec_info.get('location', 'Unknown')}")
                if exec_info.get('linkedin_url'):
                    print(f"      - LinkedIn: {exec_info.get('linkedin_url')}")
                if exec_info.get('email'):
                    print(f"      - Email: {exec_info.get('email')}")
                print()
        
        print("="*60)

def main():
    """Main function to find executives using OpenRouter API."""
    try:
        # Initialize finder
        finder = ElevatorExecutivesFinder()
        
        # Countries to process - only Turkey for testing
        countries = ["turkey"]
        
        print(f"🎯 OpenRouter Elevator Executives Finder")
        print(f"📋 Processing {len(countries)} countries")
        print(f"💡 Using Gemini 2.5 Flash Lite for executive extraction")
        
        # Process each country
        for i, country in enumerate(countries, 1):
            print(f"\n{'='*60}")
            print(f"🔍 COUNTRY {i}/{len(countries)}: {country.upper()}")
            print(f"{'='*60}")
            
            # Load detailed company results
            companies = finder.load_detailed_results(country)
            
            if not companies:
                print(f"❌ No companies found for {country.upper()}")
                continue
            
            print(f"📊 Loaded {len(companies)} companies from detailed results")
            
            # Process companies (limit to first 2 for testing to save API quota)
            executives = finder.process_companies(companies, country, max_companies=2)
            
            # Save results
            finder.save_results(executives, country)
            
            # Print summary
            finder.print_summary(executives, country)
            
            # Add delay between countries
            if i < len(countries):
                delay = 5  # 5 seconds between countries
                print(f"\n⏳ Waiting {delay} seconds before next country...")
                time.sleep(delay)
        
        print(f"\n✅ All executive searches completed!")
        print(f"📁 Check the output/ directory for results:")
        print(f"   - output/elevator_executives_turkey.json")
        print(f"   - output/elevator_executives_poland.json")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure to:")
        print("1. Set your OpenRouter API key in config.json")
        print("2. Run the second phase script (2-company_details.py) first")
        print("3. Check your internet connection")

if __name__ == "__main__":
    main()
