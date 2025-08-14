# Executive Contact Scraper - Elevator Companies Pipeline

A comprehensive 4-stage pipeline for discovering and extracting executive contact information from elevator companies in Turkey and Poland. This project uses multiple APIs and AI-powered analysis to build a complete database of business contacts.

## 🎯 Project Overview

This pipeline automates the process of finding elevator companies, identifying their key executives, and extracting contact information for business development and lead generation purposes.

### Pipeline Stages:
1. **Company Discovery** - Find elevator companies using Apollo.io
2. **Company Details** - Get detailed information using SerpAPI
3. **Executive Identification** - Extract executives using OpenRouter LLM
4. **Contact Enrichment** - Find contact details and export to Excel

## 🚀 Features

- **Multi-API Integration**: Apollo.io, SerpAPI, OpenRouter
- **AI-Powered Analysis**: LLM-based executive identification
- **Multi-Country Support**: Turkey and Poland
- **Excel Export**: Professional data export format
- **Error Handling**: Robust error handling and retry logic
- **Rate Limiting**: Respects API limits and quotas
- **Free Plan Compatible**: Works with free API tiers

## 📋 Prerequisites

- Python 3.8+
- API keys for:
  - Apollo.io
  - SerpAPI
  - OpenRouter

## 🛠️ Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Gebeshh/Executive-Contact-Scraper.git
   cd Executive-Contact-Scraper
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # or
   source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure API keys:**
   - Copy `env_template.txt` to `.env` and add your API keys
   - Configure search parameters in `config.json`

## ⚙️ Configuration

### API Keys Setup

1. **Copy the environment template**:
   ```bash
   copy env_template.txt .env
   ```

2. **Edit `.env` file and add your API keys**:
   ```env
   # Apollo.io API Key (for company and contact data)
   APOLLO_API_KEY=your_apollo_api_key_here

   # SerpAPI Key (for web search and company details)
   SERPAPI_API_KEY=your_serpapi_key_here

   # OpenRouter API Key (for AI/LLM services)
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   ```

3. **Important**: Never commit the `.env` file to version control! It's already included in `.gitignore`.

### Search Configuration

The `config.json` file contains search parameters and settings (no API keys):
```json
{
  "apollo": {
    "base_url": "https://api.apollo.io/api/v1"
  },
  "output": {
    "elevator_companies_dir": "output"
  },
  "org_search": [
    {
      "name": "turkey_elevator_companies",
      "tags": ["elevator", "lift", "vertical transportation", "asansör"],
      "country": "TR",
      "description": "Elevator companies in Turkey"
    }
  ]
}
```

### Search Configuration

Modify the search parameters in `config.json`:

- **Company Types**: Add relevant tags for elevator companies
- **Countries**: Change target countries as needed
- **Search Filters**: Adjust company size, revenue, etc.

## 📖 Usage

### Running the Complete Pipeline

The pipeline consists of 4 sequential stages. Run them in order:

#### Stage 1: Company Discovery
```bash
python 1-companies_finder.py
```
- Finds elevator companies using Apollo.io
- Output: `output/apollo_orgs_{country}_elevator_companies_simple.json`

#### Stage 2: Company Details
```bash
python 2-company_details.py
```
- Gets detailed company information using SerpAPI
- Searches for personnel information
- Output: `output/elevator_companies_{country}_detailed.json`

#### Stage 3: Executive Identification
```bash
python 3-executives_finder.py
```
- Uses OpenRouter LLM to identify executives
- Extracts C-level, managers, and key personnel
- Output: `output/elevator_executives_{country}.json`

#### Stage 4: Contact Enrichment
```bash
python 4-executive_contacts.py
```
- Finds contact information using Apollo.io
- Generates possible email patterns
- Exports final data to Excel
- Output: `output/elevator_executives_final.xlsx`

### Running Individual Stages

You can run each stage independently if you have the required input files from previous stages.

## 📊 Output Format

### JSON Outputs
Each stage produces structured JSON files with:
- Search metadata (timestamp, source, parameters)
- Company/executive data
- Error handling information

### Excel Output
Final Excel file contains:
- **Company Information**: Name, website, LinkedIn, country
- **Executive Details**: Name, title, location, LinkedIn
- **Contact Information**: Email, phone, possible email patterns
- **Metadata**: Apollo IDs, confidence scores, timestamps

## 🔧 Customization

### Adding New Countries
1. Update `config.json` with new country codes
2. Modify search parameters as needed
3. Run the pipeline for new countries

### Changing Target Industries
1. Update `org_search.tags` in `config.json`
2. Adjust search queries in each script
3. Modify LLM prompts for industry-specific roles

### API Configuration
- **Apollo.io**: Free plan supports basic organization search
- **SerpAPI**: Free plan with limited queries
- **OpenRouter**: Free tier with LLM access

## 🐛 Troubleshooting

### Common Issues

1. **API Key Errors**
   - Verify API keys in `config.json`
   - Check API key validity and permissions

2. **Rate Limiting**
   - Scripts include automatic retry logic
   - Increase delays between requests if needed

3. **File Not Found Errors**
   - Ensure previous stage completed successfully
   - Check output directory exists

4. **LLM Parsing Issues**
   - Review raw LLM responses in console output
   - Adjust prompts in `3-executives_finder.py`

### Debug Mode
Add debug prints to scripts:
```python
print(f"Debug: {variable}")
```

## 📈 Performance

### Expected Results
- **Turkey**: ~100+ elevator companies
- **Poland**: ~50+ elevator companies
- **Executives per company**: 2-5 on average
- **Contact success rate**: 60-80% with email patterns

### Optimization Tips
- Adjust `max_companies` parameter for testing
- Use smaller batches for large datasets
- Monitor API usage and quotas

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Apollo.io** for company discovery API
- **SerpAPI** for search results
- **OpenRouter** for LLM access
- **OpenAI/Gemini** for AI-powered analysis

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review API documentation

---

**Note**: This pipeline is designed for business development and lead generation. Please respect API rate limits and terms of service for all integrated services. 