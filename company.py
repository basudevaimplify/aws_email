#!/usr/bin/env python3
"""
Company website scraper using Apify for enhanced cold email personalization
"""
import os
import logging
from typing import Dict, Optional
from apify_client import ApifyClient
from apify_client.errors import ApifyApiError
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Disable Apify logging
logging.getLogger('apify_client').setLevel(logging.ERROR)
logging.getLogger('apify').setLevel(logging.ERROR)
logging.getLogger('httpx').setLevel(logging.ERROR)

class CompanyScraper:
    """Scrapes company websites to gather information for personalized cold emails"""
    
    def __init__(self):
        # Load .env file to ensure environment variables are available
        load_dotenv()
        
        # Get Apify token from environment - check multiple possible keys
        self.token = os.getenv("APIFY_API_KEY", "") or os.getenv("APIFY_API_TOKEN", "")
        
        if not self.token:
            print("⚠️  No valid APIFY_API_KEY found - company scraping will use fallback mode")
            print("   To enable web scraping, set APIFY_API_KEY in your environment variables")
            self.client = None
            self.actor = None
        else:
            try:
                self.client = ApifyClient(self.token)
                self.actor = "apify/website-content-crawler"
                print("✅ Apify client initialized successfully")
            except Exception as e:
                print(f"⚠️  Failed to initialize Apify client: {e}")
                self.client = None
                self.actor = None
    
    def scrape_company_website(self, company_url: str) -> Dict:
        """
        Scrape a company website and extract relevant information
        
        Args:
            company_url: The company website URL to scrape
            
        Returns:
            Dict containing scraped company information
        """
        print(f"🔍 Scraping company website: {company_url}")
        
        # Check if Apify client is available
        if not self.client:
            print("⚠️  Apify API not configured - using fallback company info")
            return self._create_fallback_info(company_url)
        
        # Configure scraping parameters
        run_input = {
            "startUrls": [{"url": company_url}],
            "useSitemaps": False,
            "respectRobotsTxtFile": True,
            "crawlerType": "playwright:adaptive",
            "includeUrlGlobs": [f"{company_url}/*"],
            "excludeUrlGlobs": [],
            "keepUrlFragments": False,
            "ignoreCanonicalUrl": False,
            "ignoreHttpsErrors": False,
            
            # Crawling limits
            "maxCrawlDepth": 3,  # Reduced for faster results
            "maxCrawlPages": 20,  # Reduced for faster results
            "initialConcurrency": 2,
            "maxConcurrency": 4,
            
            # Request settings
            "initialCookies": [],
            "proxyConfiguration": {"useApifyProxy": True},
            "maxSessionRotations": 5,
            "maxRequestRetries": 3,
            "requestTimeoutSecs": 30,  # Reduced timeout
            
            # Content processing
            "minFileDownloadSpeedKBps": 128,
            "dynamicContentWaitSecs": 3,  # Reduced wait time
            "waitForSelector": "",
            "softWaitForSelector": "",
            "maxScrollHeightPixels": 2000,  # Reduced scrolling
            
            # Element filtering
            "keepElementsCssSelector": "",
            "removeElementsCssSelector": """nav, footer, script, style, noscript, svg, img[src^='data:'],
            [role="alert"],
            [role="banner"],
            [role="dialog"],
            [role="alertdialog"],
            [role="region"][aria-label*="skip" i],
            [aria-modal="true"]""",
            
            # Content options
            "removeCookieWarnings": True,
            "blockMedia": True,
            "expandIframes": False,  # Disabled for speed
            "clickElementsCssSelector": '',
            
            # Output format
            "htmlTransformer": "readableText",
            "readableTextCharThreshold": 100,
            "aggressivePrune": True,  # More aggressive pruning
            
            # Debug settings
            "debugMode": False,
            "debugLog": False,
            "verboseLog": False,
            
            # Save options
            "saveHtml": False,
            "saveHtmlAsFile": False,
            "saveMarkdown": True,
            "saveFiles": False,
            "saveScreenshots": False,
            
            "maxResults": 50,  # Reduced results
            "clientSideMinChangePercentage": 15,
            "renderingTypeDetectionPercentage": 10,
        }
        
        try:
            # Try different build tags in order
            for build_tag in [None, "stable", "beta", "latest"]:
                try:
                    if build_tag:
                        print(f"🔄 Trying actor build: {build_tag}")
                        run = self.client.actor(self.actor).call(run_input=run_input, build=build_tag)
                    else:
                        print(f"🔄 Trying default actor build")
                        run = self.client.actor(self.actor).call(run_input=run_input)
                    
                    if run:
                        print("✅ Scraping successful!")
                        return self._extract_company_info(run, company_url)
                        
                except ApifyApiError as e:
                    print(f"⚠️ Build {build_tag} failed: {e}")
                    continue
            
            # If all builds failed
            print("❌ All actor builds failed")
            return self._create_fallback_info(company_url)
            
        except Exception as e:
            print(f"❌ Scraping error: {e}")
            return self._create_fallback_info(company_url)
    
    def _extract_company_info(self, run_dict: Dict, company_url: str) -> Dict:
        """Extract and structure company information from scraped data"""
        dataset_id = run_dict["defaultDatasetId"]
        
        company_info = {
            "company_url": company_url,
            "company_name": "",
            "description": "",
            "services": [],
            "products": [],
            "about": "",
            "contact_info": {},
            "key_people": [],
            "recent_news": [],
            "full_content": "",
            "page_titles": []
        }
        
        all_content = []
        
        try:
            # Iterate through scraped items
            for item in self.client.dataset(dataset_id).iterate_items():
                url = item.get("url") or item.get("request", {}).get("url", "")
                title = (item.get("metadata") or {}).get("title", "")
                text = item.get("text") or item.get("readableText") or item.get("markdown") or ""
                
                if title:
                    company_info["page_titles"].append(title)
                    
                    # Extract company name from homepage title
                    if not company_info["company_name"] and url == company_url:
                        company_info["company_name"] = self._extract_company_name_from_title(title)
                
                if text.strip():
                    all_content.append(text.strip())
                    
                    # Extract specific information based on URL patterns
                    url_lower = url.lower()
                    text_lower = text.lower()
                    
                    if any(keyword in url_lower for keyword in ['about', 'company', 'team']):
                        company_info["about"] += f" {text.strip()}"
                    
                    if any(keyword in url_lower for keyword in ['service', 'product', 'solution']):
                        company_info["services"].extend(self._extract_services_from_text(text))
                    
                    if any(keyword in url_lower for keyword in ['contact', 'reach']):
                        contact_info = self._extract_contact_info(text)
                        company_info["contact_info"].update(contact_info)
                    
                    if any(keyword in url_lower for keyword in ['news', 'blog', 'press']):
                        company_info["recent_news"].extend(self._extract_news_items(text))
            
            # Combine all content
            company_info["full_content"] = "\n\n".join(all_content)
            
            # Extract company description from combined content
            if not company_info["description"]:
                company_info["description"] = self._extract_company_description(company_info["full_content"])
            
            # Clean up and limit content size
            company_info = self._clean_and_limit_content(company_info)
            
            print(f"📊 Extracted info for: {company_info['company_name'] or 'Unknown Company'}")
            return company_info
            
        except Exception as e:
            print(f"❌ Error extracting company info: {e}")
            return self._create_fallback_info(company_url)
    
    def _extract_company_name_from_title(self, title: str) -> str:
        """Extract company name from page title"""
        # Remove common suffixes
        suffixes = [' - Home', ' | Home', ' - Official Site', ' | Official Site', 
                   ' - Company', ' | Company', ' Inc.', ' LLC', ' Ltd.']
        
        name = title
        for suffix in suffixes:
            name = name.replace(suffix, '')
        
        return name.strip()
    
    def _extract_services_from_text(self, text: str) -> list:
        """Extract services/products from text"""
        services = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if len(line) > 10 and len(line) < 100:  # Reasonable service description length
                if any(keyword in line.lower() for keyword in ['service', 'solution', 'product', 'offer']):
                    services.append(line)
        
        return services[:5]  # Limit to top 5 services
    
    def _extract_contact_info(self, text: str) -> Dict:
        """Extract contact information from text"""
        import re
        
        contact_info = {}
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contact_info["email"] = emails[0]
        
        # Extract phone
        phone_pattern = r'[\+]?[1-9]?[0-9]{7,15}'
        phones = re.findall(phone_pattern, text)
        if phones:
            contact_info["phone"] = phones[0]
        
        # Extract address (simple approach)
        if "address" in text.lower():
            lines = text.split('\n')
            for i, line in enumerate(lines):
                if "address" in line.lower() and i + 1 < len(lines):
                    contact_info["address"] = lines[i + 1].strip()
                    break
        
        return contact_info
    
    def _extract_news_items(self, text: str) -> list:
        """Extract recent news or blog items"""
        news_items = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            if len(line) > 20 and len(line) < 200:  # Reasonable news title length
                if any(keyword in line.lower() for keyword in ['announce', 'launch', 'release', 'new']):
                    news_items.append(line)
        
        return news_items[:3]  # Limit to top 3 news items
    
    def _extract_company_description(self, full_content: str) -> str:
        """Extract a company description from the full content"""
        lines = full_content.split('\n')
        
        # Look for description-like content
        for line in lines:
            line = line.strip()
            if len(line) > 50 and len(line) < 500:  # Reasonable description length
                if any(keyword in line.lower() for keyword in ['we are', 'company', 'business', 'specialize']):
                    return line
        
        # Fallback: return first substantial paragraph
        for line in lines:
            line = line.strip()
            if len(line) > 100:
                return line[:400] + "..." if len(line) > 400 else line
        
        return "Company information extracted from website"
    
    def _clean_and_limit_content(self, company_info: Dict) -> Dict:
        """Clean up and limit content size to avoid token limits"""
        # Limit full content to reasonable size
        if len(company_info["full_content"]) > 3000:
            company_info["full_content"] = company_info["full_content"][:3000] + "..."
        
        # Clean up about section
        company_info["about"] = company_info["about"].strip()[:1000]
        
        # Remove duplicates from services
        company_info["services"] = list(set(company_info["services"]))[:10]
        
        # Clean up description
        if len(company_info["description"]) > 500:
            company_info["description"] = company_info["description"][:500] + "..."
        
        return company_info
    
    def _create_fallback_info(self, company_url: str) -> Dict:
        """Create fallback company info when scraping fails"""
        return {
            "company_url": company_url,
            "company_name": self._extract_domain_name(company_url),
            "description": "Unable to scrape detailed company information",
            "services": [],
            "products": [],
            "about": "",
            "contact_info": {},
            "key_people": [],
            "recent_news": [],
            "full_content": f"Company website: {company_url}",
            "page_titles": [],
            "scraping_status": "failed"
        }
    
    def _extract_domain_name(self, url: str) -> str:
        """Extract company name from domain"""
        from urllib.parse import urlparse
        
        try:
            domain = urlparse(url).netloc
            # Remove www. and .com/.org etc
            domain = domain.replace('www.', '')
            domain = domain.split('.')[0]
            return domain.title()
        except:
            return "Unknown Company"