import json
import requests
import time
from typing import List, Dict, Any
from datetime import datetime
import os
import pandas as pd
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class ExecutiveContactFinder:
    def __init__(self, config_file: str = "config.json"):
        """Initialize the executive contact finder using Apollo.io."""
        self.config = self.load_config(config_file)
        
        # Get API key from environment variable
        self.apollo_api_key = os.getenv("APOLLO_API_KEY")
        if not self.apollo_api_key:
            raise ValueError("APOLLO_API_KEY environment variable not set. Please check your .env file.")
            
        self.apollo_base_url = "https://api.apollo.io/v1"
        
    def load_config(self, config_file: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Config file {config_file} not found")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON in {config_file}")
    
    def load_executive_results(self, country: str) -> List[Dict[str, Any]]:
        """Load executive results for a specific country."""
        filename = f"output/elevator_executives_{country}.json"
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("executives", [])
        except FileNotFoundError:
            print(f"❌ File not found: {filename}")
            print("Please run the third phase script (3-executives_finder.py) first")
            return []
        except json.JSONDecodeError:
            print(f"❌ Invalid JSON in file: {filename}")
            return []
    
    def search_person_contacts(self, person_name: str, company_name: str, linkedin_url: str = "") -> Dict[str, Any]:
        """Search for person contacts using Apollo.io."""
        print(f"    🔍 Searching contacts for: {person_name} at {company_name}")
        
        # Try multiple approaches to find contact information
        
        # Approach 1: Try Apollo.io people search with different parameters
        contact_info = self.try_apollo_people_search(person_name, company_name, linkedin_url)
        
        # Approach 2: If Apollo.io doesn't work, try to extract from LinkedIn URL
        if not contact_info.get("email") and not contact_info.get("phone"):
            contact_info = self.extract_from_linkedin(person_name, company_name, linkedin_url)
        
        # Approach 3: Try to find company contact information
        if not contact_info.get("email") and not contact_info.get("phone"):
            contact_info = self.find_company_contacts(company_name, person_name)
        
        return contact_info
    
    def try_apollo_people_search(self, person_name: str, company_name: str, linkedin_url: str = "") -> Dict[str, Any]:
        """Try to find person using Apollo.io people search."""
        try:
            # Try with just the person name first
            params = {
                "api_key": self.apollo_api_key,
                "q_person_name": person_name,
                "page": 1,
                "per_page": 5
            }
            
            print(f"      🔍 Trying Apollo.io search for: {person_name}")
            response = requests.get(f"{self.apollo_base_url}/people/search", params=params)
            
            if response.status_code == 200:
                data = response.json()
                people = data.get("people", [])
                
                if people:
                    # Look for the best match
                    for person in people:
                        person_company = person.get("organization_name", "")
                        if company_name.lower() in person_company.lower() or person_company.lower() in company_name.lower():
                            return {
                                "person_name": person_name,
                                "company_name": company_name,
                                "apollo_person_id": person.get("id"),
                                "title": person.get("title"),
                                "email": person.get("email"),
                                "phone": person.get("phone"),
                                "linkedin_url": person.get("linkedin_url") or linkedin_url,
                                "location": person.get("location"),
                                "seniority": person.get("seniority"),
                                "confidence_score": person.get("confidence_score"),
                                "found_at": datetime.now().isoformat(),
                                "source": "apollo_people_search"
                            }
            
            print(f"      ⚠️  No exact match found in Apollo.io")
            
        except Exception as e:
            print(f"      ❌ Apollo.io search error: {e}")
        
        # Return basic structure if no match found
        return {
            "person_name": person_name,
            "company_name": company_name,
            "apollo_person_id": None,
            "title": None,
            "email": None,
            "phone": None,
            "linkedin_url": linkedin_url,
            "location": None,
            "seniority": None,
            "confidence_score": None,
            "found_at": datetime.now().isoformat(),
            "source": "basic_info"
        }
    
    def extract_from_linkedin(self, person_name: str, company_name: str, linkedin_url: str = "") -> Dict[str, Any]:
        """Try to extract contact information from LinkedIn URL."""
        if not linkedin_url:
            return {}
        
        print(f"      🔍 Analyzing LinkedIn URL: {linkedin_url}")
        
        # Extract LinkedIn profile ID if possible
        linkedin_id = None
        if "linkedin.com/in/" in linkedin_url:
            linkedin_id = linkedin_url.split("linkedin.com/in/")[-1].split("/")[0]
        
        # For now, we'll return the LinkedIn info
        # In a real implementation, you might want to scrape the LinkedIn page
        # or use a LinkedIn API service
        
        return {
            "person_name": person_name,
            "company_name": company_name,
            "apollo_person_id": None,
            "title": None,
            "email": None,
            "phone": None,
            "linkedin_url": linkedin_url,
            "linkedin_id": linkedin_id,
            "location": None,
            "seniority": None,
            "confidence_score": None,
            "found_at": datetime.now().isoformat(),
            "source": "linkedin_analysis"
        }
    
    def find_company_contacts(self, company_name: str, person_name: str) -> Dict[str, Any]:
        """Try to find company contact information."""
        print(f"      🔍 Looking for company contacts: {company_name}")
        
        try:
            # Try to find the company in Apollo.io
            params = {
                "api_key": self.apollo_api_key,
                "q_organization_name": company_name,
                "page": 1,
                "per_page": 5
            }
            
            response = requests.get(f"{self.apollo_base_url}/organizations/search", params=params)
            
            if response.status_code == 200:
                data = response.json()
                organizations = data.get("organizations", [])
                
                if organizations:
                    org = organizations[0]  # Get the first match
                    return {
                        "person_name": person_name,
                        "company_name": company_name,
                        "apollo_person_id": None,
                        "title": None,
                        "email": None,
                        "phone": None,
                        "linkedin_url": "",
                        "company_website": org.get("website_url"),
                        "company_phone": org.get("phone"),
                        "company_email": org.get("email"),
                        "location": org.get("location"),
                        "seniority": None,
                        "confidence_score": None,
                        "found_at": datetime.now().isoformat(),
                        "source": "company_search"
                    }
            
        except Exception as e:
            print(f"      ❌ Company search error: {e}")
        
        return {}
    
    def generate_email_patterns(self, person_name: str, company_name: str) -> List[str]:
        """Generate possible email patterns for a person."""
        # Clean company name for domain
        company_domain = company_name.lower().replace(" ", "").replace(".", "").replace(",", "")
        
        # Split person name
        name_parts = person_name.lower().split()
        
        if len(name_parts) >= 2:
            first_name = name_parts[0]
            last_name = name_parts[-1]
            
            # Common email patterns
            patterns = [
                f"{first_name}.{last_name}@{company_domain}.com",
                f"{first_name}{last_name}@{company_domain}.com",
                f"{first_name[0]}{last_name}@{company_domain}.com",
                f"{first_name}@{company_domain}.com",
                f"{last_name}@{company_domain}.com",
                f"{first_name}.{last_name}@{company_domain}.com.tr",  # Turkey
                f"{first_name}.{last_name}@{company_domain}.pl",      # Poland
            ]
            
            return patterns
        
        return []
    
    def process_executives(self, executives: List[Dict[str, Any]], country: str) -> List[Dict[str, Any]]:
        """Process executives and find their contact information."""
        print(f"\n🚀 Processing {len(executives)} executives for {country.upper()}")
        
        enriched_executives = []
        
        for i, executive in enumerate(executives, 1):
            person_name = executive.get("name", "Unknown")
            company_name = executive.get("company", "Unknown")
            linkedin_url = executive.get("linkedin_url", "")
            
            print(f"\n[{i}/{len(executives)}] Processing: {person_name}")
            
            # Get contact information
            contact_info = self.search_person_contacts(person_name, company_name, linkedin_url)
            
            # Generate possible email patterns
            if not contact_info.get("email"):
                email_patterns = self.generate_email_patterns(person_name, company_name)
                if email_patterns:
                    contact_info["possible_emails"] = email_patterns
                    print(f"      💡 Generated {len(email_patterns)} possible email patterns")
            
            if contact_info:
                # Merge executive data with contact info
                enriched_executive = {
                    **executive,
                    **contact_info
                }
                enriched_executives.append(enriched_executive)
            else:
                # Keep original data if no contact info found
                enriched_executives.append(executive)
            
            # Add delay to respect API limits
            if i < len(executives):
                delay = 2  # 2 seconds between searches
                print(f"    ⏳ Waiting {delay} seconds...")
                time.sleep(delay)
        
        return enriched_executives
    
    def save_results(self, enriched_executives: List[Dict[str, Any]], country: str):
        """Save enriched executive results to JSON file."""
        # Create output directory if it doesn't exist
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        filename = f"output/elevator_executives_{country}_enriched.json"
        
        # Prepare results data
        results = {
            "search_info": {
                "country": country.upper(),
                "total_executives": len(enriched_executives),
                "enriched_at": datetime.now().isoformat(),
                "source": "enhanced_contact_search"
            },
            "executives": enriched_executives
        }
        
        try:
            # Save to temporary file first, then rename to avoid corruption
            temp_file = filename + ".tmp"
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            os.replace(temp_file, filename)
            
            print(f"\n✅ Results saved to: {filename}")
            print(f"📊 Total executives enriched: {len(enriched_executives)}")
            
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    def export_to_excel(self, all_executives: List[Dict[str, Any]]):
        """Export all executive data to Excel file."""
        if not all_executives:
            print("❌ No executive data to export")
            return
        
        # Create output directory if it doesn't exist
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        filename = f"output/elevator_executives_final.xlsx"
        
        try:
            # Prepare data for Excel
            excel_data = []
            
            for executive in all_executives:
                # Extract company data from the nested structure
                company_data = executive.get("company_data", {})
                if isinstance(company_data, dict):
                    country = company_data.get("country", "")
                    website = company_data.get("website", "")
                    linkedin = company_data.get("linkedin", "")
                else:
                    country = ""
                    website = ""
                    linkedin = ""
                
                # Format possible emails
                possible_emails = executive.get("possible_emails", [])
                possible_emails_str = "; ".join(possible_emails) if possible_emails else ""
                
                row = {
                    "Country": country,
                    "Company Name": executive.get("company", ""),
                    "Company Website": website,
                    "Company LinkedIn": linkedin,
                    "Executive Name": executive.get("name", ""),
                    "Title": executive.get("title", ""),
                    "Location": executive.get("location", ""),
                    "Executive LinkedIn": executive.get("linkedin_url", ""),
                    "Email": executive.get("email", ""),
                    "Phone": executive.get("phone", ""),
                    "Possible Emails": possible_emails_str,
                    "Company Phone": executive.get("company_phone", ""),
                    "Company Email": executive.get("company_email", ""),
                    "Apollo Person ID": executive.get("apollo_person_id", ""),
                    "Seniority": executive.get("seniority", ""),
                    "Confidence Score": executive.get("confidence_score", ""),
                    "Found Date": executive.get("found_at", ""),
                    "Source": executive.get("source", "")
                }
                excel_data.append(row)
            
            # Create DataFrame
            df = pd.DataFrame(excel_data)
            
            # Save to Excel
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Elevator Executives', index=False)
                
                # Auto-adjust column widths
                worksheet = writer.sheets['Elevator Executives']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"\n✅ Excel file saved to: {filename}")
            print(f"📊 Total rows exported: {len(excel_data)}")
            
        except Exception as e:
            print(f"❌ Error exporting to Excel: {e}")
    
    def print_summary(self, enriched_executives: List[Dict[str, Any]], country: str):
        """Print a summary of the contact enrichment results."""
        print("\n" + "="*60)
        print("EXECUTIVE CONTACT ENRICHMENT SUMMARY")
        print("="*60)
        
        print(f"🔍 Search Criteria:")
        print(f"   - Country: {country.upper()}")
        print(f"   - Total executives processed: {len(enriched_executives)}")
        print(f"   - Source: Enhanced Contact Search")
        
        if enriched_executives:
            # Analyze results
            with_email = sum(1 for exec_info in enriched_executives if exec_info.get("email"))
            with_phone = sum(1 for exec_info in enriched_executives if exec_info.get("phone"))
            with_possible_emails = sum(1 for exec_info in enriched_executives if exec_info.get("possible_emails"))
            with_linkedin = sum(1 for exec_info in enriched_executives if exec_info.get("linkedin_url"))
            
            print(f"\n📊 Results Analysis:")
            print(f"   - With direct email: {with_email} ({with_email/len(enriched_executives)*100:.1f}%)")
            print(f"   - With phone: {with_phone} ({with_phone/len(enriched_executives)*100:.1f}%)")
            print(f"   - With possible emails: {with_possible_emails} ({with_possible_emails/len(enriched_executives)*100:.1f}%)")
            print(f"   - With LinkedIn: {with_linkedin} ({with_linkedin/len(enriched_executives)*100:.1f}%)")
            
            # Show sample executives with contact info
            print(f"\n👤 Sample Executives with Contact Info:")
            for i, exec_info in enumerate(enriched_executives[:5], 1):
                print(f"   {i}. {exec_info.get('name', 'Unknown')}")
                print(f"      - Title: {exec_info.get('title', 'Unknown')}")
                print(f"      - Company: {exec_info.get('company', 'Unknown')}")
                print(f"      - Email: {exec_info.get('email', 'Not found')}")
                print(f"      - Phone: {exec_info.get('phone', 'Not found')}")
                print(f"      - LinkedIn: {exec_info.get('linkedin_url', 'Not found')}")
                if exec_info.get("possible_emails"):
                    print(f"      - Possible emails: {', '.join(exec_info['possible_emails'][:3])}")
                print()
        
        print("="*60)

def main():
    """Main function to find executive contacts using Apollo.io and export to Excel."""
    try:
        # Initialize finder
        finder = ExecutiveContactFinder()
        
        # Countries to process
        countries = ["turkey", "poland"]
        
        print(f"🎯 Enhanced Executive Contact Finder")
        print(f"📋 Processing {len(countries)} countries")
        print(f"💡 Using multiple methods for contact enrichment")
        
        all_enriched_executives = []
        
        # Process each country
        for i, country in enumerate(countries, 1):
            print(f"\n{'='*60}")
            print(f"🔍 COUNTRY {i}/{len(countries)}: {country.upper()}")
            print(f"{'='*60}")
            
            # Load executive results
            executives = finder.load_executive_results(country)
            
            if not executives:
                print(f"❌ No executives found for {country.upper()}")
                continue
            
            print(f"📊 Loaded {len(executives)} executives from results")
            
            # Process executives and find contacts
            enriched_executives = finder.process_executives(executives, country)
            
            # Save results
            finder.save_results(enriched_executives, country)
            
            # Print summary
            finder.print_summary(enriched_executives, country)
            
            # Add to all executives list
            all_enriched_executives.extend(enriched_executives)
            
            # Add delay between countries
            if i < len(countries):
                delay = 3  # 3 seconds between countries
                print(f"\n⏳ Waiting {delay} seconds before next country...")
                time.sleep(delay)
        
        # Export all data to Excel
        print(f"\n{'='*60}")
        print(f"📊 EXPORTING TO EXCEL")
        print(f"{'='*60}")
        finder.export_to_excel(all_enriched_executives)
        
        print(f"\n✅ All contact enrichment completed!")
        print(f"📁 Check the output/ directory for results:")
        print(f"   - output/elevator_executives_turkey_enriched.json")
        print(f"   - output/elevator_executives_poland_enriched.json")
        print(f"   - output/elevator_executives_final.xlsx")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure to:")
        print("1. Set your Apollo.io API key in config.json")
        print("2. Run the third phase script (3-executives_finder.py) first")
        print("3. Check your internet connection")

if __name__ == "__main__":
    main()
