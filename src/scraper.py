import requests
from bs4 import BeautifulSoup
import json
import time
import re

def scrape_routine(routines: list[dict]):
    for routine in routines:
        print(f"Scraping routine: {routine.get('name', 'Unknown')}")
        
        url = routine.get('url', '').strip()
        if not url:
            print(f"  Error: No URL specified for routine {routine.get('name', 'Unknown')}")
            continue
            
        try:
            targeted = routine.get('targeted', False)
            targets = routine.get('targets', [])
            
            if targeted and targets:
                scraped_data = scrape_url_targeted(url, targets)
            else:
                scraped_data = scrape_url_simple(url)
                
            save_scraped_data(routine.get('name', 'Unknown'), scraped_data)
            
        except Exception as e:
            print(f"  Error scraping {url}: {str(e)}")

def scrape_url_simple(url: str) -> dict:
    print(f"  Scraping URL: {url}")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    
    content_type = response.headers.get('content-type', '').lower()
    
    if 'application/json' in content_type:
        return scrape_json_simple(response.json(), url)
    else:
        return scrape_html_simple(response.content, url)

def scrape_html_simple(content: bytes, url: str) -> dict:
    soup = BeautifulSoup(content, 'html.parser')
    
    all_text = []
    for text in soup.stripped_strings:
        if text.strip():
            all_text.append(text.strip())
    
    all_links = []
    for link in soup.find_all('a', href=True):
        all_links.append({
            'text': link.get_text(strip=True),
            'href': link['href']
        })
    
    all_images = []
    for img in soup.find_all('img'):
        all_images.append({
            'src': img.get('src', ''),
            'alt': img.get('alt', '')
        })
    
    scraped_data = {
        'url': url,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data': [{
            'all_text': all_text,
            'all_links': all_links,
            'all_images': all_images,
            'raw_html': str(soup)
        }]
    }
    
    return scraped_data

def scrape_json_simple(json_data: dict, url: str) -> dict:
    all_text = []
    
    def extract_text_from_json(obj, path=""):
        if isinstance(obj, dict):
            for key, value in obj.items():
                current_path = f"{path}.{key}" if path else key
                extract_text_from_json(value, current_path)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                current_path = f"{path}[{i}]"
                extract_text_from_json(item, current_path)
        elif isinstance(obj, (str, int, float)):
            all_text.append(str(obj))
    
    extract_text_from_json(json_data)
    
    scraped_data = {
        'url': url,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data': [{
            'all_text': all_text,
            'raw_json': json_data
        }]
    }
    
    return scraped_data

def scrape_url_targeted(url: str, targets: list) -> dict:
    print(f"  Scraping URL: {url} with {len(targets)} targets")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    
    content_type = response.headers.get('content-type', '').lower()
    
    if 'application/json' in content_type:
        return scrape_json_targeted(response.json(), url, targets)
    else:
        return scrape_html_targeted(response.content, url, targets)

def scrape_html_targeted(content: bytes, url: str, targets: list) -> dict:
    soup = BeautifulSoup(content, 'html.parser')
    
    all_matches = []
    all_target_keys = []
    
    for target in targets:
        element_id = target.get('element_id', '').strip()
        search_words = target.get('search_words', [])
        full_sentence = target.get('full_sentence', False)
        xpath_search = target.get('xpath_search', {})
        
        if element_id:
            all_target_keys.append(element_id)
            
            # Check if xpath_search is activated
            if xpath_search.get('activate', False):
                # Use XPath for searching
                xpath = xpath_search.get('xpath', '')
                if xpath:
                    content_list = scrape_html_target_xpath(soup, xpath, search_words, full_sentence)
                else:
                    content_list = []
            else:
                # Use normal element search
                content_list = scrape_html_target(soup, element_id, search_words, full_sentence)
            
            if content_list:
                all_matches.append((element_id, content_list))
            else:
                all_matches.append((element_id, []))
    
    combined_data = combine_matches(all_matches, all_target_keys)
    
    scraped_data = {
        'url': url,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data': combined_data
    }
    
    return scraped_data

def scrape_json_targeted(json_data: dict, url: str, targets: list) -> dict:
    all_matches = []
    all_target_keys = []
    
    for target in targets:
        element_id = target.get('element_id', '').strip()
        search_words = target.get('search_words', [])
        full_sentence = target.get('full_sentence', False)
        
        if element_id:
            all_target_keys.append(element_id)
            content_list = scrape_json_target(json_data, element_id, search_words, full_sentence)
            if content_list:
                all_matches.append((element_id, content_list))
            else:
                all_matches.append((element_id, []))
    
    combined_data = combine_matches(all_matches, all_target_keys)
    
    scraped_data = {
        'url': url,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'data': combined_data
    }
    
    return scraped_data

def scrape_html_target_xpath(soup: BeautifulSoup, xpath: str, search_words: list, full_sentence: bool) -> list:
    # Check if XPath ends with /text()
    extract_text = False
    if xpath.endswith('/text()'):
        extract_text = True
        xpath = xpath[:-6]  # Remove /text() from the end
    
    elements = find_elements_by_xpath(soup, xpath)
    
    if not elements:
        return []
    
    content = []
    
    if extract_text:
        # If /text() was specified, extract text content directly
        for element in elements:
            if hasattr(element, 'get_text'):
                # It's a BeautifulSoup element
                text_content = element.get_text(strip=True)
            else:
                # It's already text content
                text_content = str(element).strip()
            
            if text_content:
                if not search_words:
                    content.append(text_content)
                else:
                    if full_sentence:
                        sentences = re.split(r'[.!?]+', text_content)
                        for sentence in sentences:
                            sentence = sentence.strip()
                            if sentence and any(word.lower() in sentence.lower() for word in search_words):
                                content.append(sentence)
                    else:
                        for word in search_words:
                            if word.lower() in text_content.lower():
                                content.append(word)
    else:
        # Normal element processing
        for element in elements:
            element_content = extract_text_recursive(element, search_words, full_sentence)
            if element_content:
                content.append(' '.join(element_content))
    
    return content

def scrape_html_target(soup: BeautifulSoup, element_id: str, search_words: list, full_sentence: bool) -> list:
    elements = []
    
    if element_id:
        element_by_id = soup.find(id=element_id)
        if element_by_id:
            elements.append(element_by_id)
        
        elements_by_class = soup.find_all(class_=element_id)
        elements.extend(elements_by_class)
        
        elements_by_tag = soup.find_all(element_id)
        elements.extend(elements_by_tag)
        
        elements_by_attr = soup.find_all(attrs={element_id: True})
        elements.extend(elements_by_attr)
        
        elements_by_slot = soup.find_all(attrs={'slot': element_id})
        elements.extend(elements_by_slot)
        
        elements_by_data_id = soup.find_all(attrs={'data-id': element_id})
        elements.extend(elements_by_data_id)
        
        elements_by_data_testid = soup.find_all(attrs={'data-testid': element_id})
        elements.extend(elements_by_data_testid)
        
        elements_by_data_name = soup.find_all(attrs={'data-name': element_id})
        elements.extend(elements_by_data_name)
        
        elements_by_name = soup.find_all(attrs={'name': element_id})
        elements.extend(elements_by_name)
        
        elements_by_a_tag = soup.find_all('a', attrs={element_id: True})
        elements.extend(elements_by_a_tag)
        
        elements_by_span_tag = soup.find_all('span', attrs={element_id: True})
        elements.extend(elements_by_span_tag)
        
        elements_by_p_tag = soup.find_all('p', attrs={element_id: True})
        elements.extend(elements_by_p_tag)
        
        # Handle XPath-like paths
        if element_id.startswith('/') or element_id.startswith('//'):
            elements_by_xpath = find_elements_by_xpath(soup, element_id)
            elements.extend(elements_by_xpath)
    
    if not elements:
        return []
    
    content = []
    
    for element in elements:
        element_content = extract_text_recursive(element, search_words, full_sentence)
        if element_content:
            content.append(' '.join(element_content))
    
    return content

def find_elements_by_xpath(soup: BeautifulSoup, xpath: str) -> list:
    elements = []
    
    try:
        # Handle //*[@id="..."] syntax
        if xpath.startswith('//*[@id="') and '"]' in xpath:
            id_value = xpath.split('[@id="')[1].split('"]')[0]
            found_elements = soup.find_all(attrs={'id': id_value})
            elements.extend(found_elements)
            
            # If there's more path after the ID, continue navigation
            remaining_path = xpath.split('"]')[1]
            if remaining_path:
                for element in found_elements:
                    sub_elements = find_elements_by_xpath(element, remaining_path)
                    elements.extend(sub_elements)
            return elements
        
        # Handle regular XPath paths
        if xpath.startswith('/'):
            xpath = xpath[1:]
        elif xpath.startswith('//'):
            xpath = xpath[2:]
        
        path_parts = xpath.split('/')
        current_elements = [soup]
        
        # Follow the exact path to the final elements
        for i, part in enumerate(path_parts):
            if not part:
                continue
                
            new_elements = []
            
            for element in current_elements:
                if part.endswith(']'):
                    # Handle indexed elements like div[1], a[2], p[1]
                    tag_name = part.split('[')[0]
                    index_str = part.split('[')[1].split(']')[0]
                    try:
                        index = int(index_str) - 1  # Convert to 0-based index
                        found_elements = element.find_all(tag_name)
                        if 0 <= index < len(found_elements):
                            new_elements.append(found_elements[index])
                    except (ValueError, IndexError):
                        continue
                else:
                    # Handle regular tag names
                    found_elements = element.find_all(part)
                    new_elements.extend(found_elements)
            
            current_elements = new_elements
            
            if not current_elements:
                break
        
        # Only return the final elements (not intermediate ones)
        elements.extend(current_elements)
        
    except Exception as e:
        print(f"Error parsing XPath {xpath}: {e}")
    
    return elements

def extract_text_recursive(element, search_words: list, full_sentence: bool) -> list:
    content = []
    seen_text = set()
    
    def process_element(el):
        # Get only the direct text content, not from children
        direct_text = ''
        for content_item in el.contents:
            if isinstance(content_item, str):
                direct_text += content_item
        
        element_text = direct_text.strip()
        
        if not element_text:
            return
            
        if element_text in seen_text:
            return
            
        seen_text.add(element_text)
        
        if not search_words:
            content.append(element_text)
        else:
            if full_sentence:
                sentences = re.split(r'[.!?]+', element_text)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if sentence and any(word.lower() in sentence.lower() for word in search_words):
                        content.append(sentence)
            else:
                for word in search_words:
                    if word.lower() in element_text.lower():
                        content.append(word)
    
    def recursive_search(el):
        children = el.find_all(recursive=False)
        
        if not children:
            # Leaf element - process it
            process_element(el)
        else:
            # Has children - check if parent has direct text
            direct_text = ''
            for content_item in el.contents:
                if isinstance(content_item, str):
                    direct_text += content_item
            
            if direct_text.strip():
                # Parent has direct text - process it
                process_element(el)
            
            # Process children
            for child in children:
                recursive_search(child)
    
    recursive_search(element)
    return content

def scrape_json_target(json_data: dict, element_id: str, search_words: list, full_sentence: bool) -> list:
    content = []
    
    def search_json_for_key(obj, target_key, path=""):
        if isinstance(obj, dict):
            for key, value in obj.items():
                current_path = f"{path}.{key}" if path else key
                if key == target_key:
                    if isinstance(value, (str, int, float)):
                        content.append(str(value))
                    elif isinstance(value, (list, dict)):
                        content.append(str(value))
                else:
                    search_json_for_key(value, target_key, current_path)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                current_path = f"{path}[{i}]"
                search_json_for_key(item, target_key, current_path)
    
    if element_id:
        search_json_for_key(json_data, element_id)
    
    if search_words and content:
        filtered_content = []
        for item in content:
            if full_sentence:
                sentences = re.split(r'[.!?]+', item)
                for sentence in sentences:
                    sentence = sentence.strip()
                    if sentence and any(word.lower() in sentence.lower() for word in search_words):
                        filtered_content.append(sentence)
            else:
                for word in search_words:
                    if word.lower() in item.lower():
                        filtered_content.append(word)
        content = filtered_content
    
    return content

def combine_matches(all_matches: list, all_target_keys: list) -> list:
    if not all_matches:
        return []
    
    max_length = max(len(content_list) for _, content_list in all_matches) if any(content_list for _, content_list in all_matches) else 0
    
    if max_length == 0:
        combined_data = []
        for i in range(1):
            match_json = {}
            for key in all_target_keys:
                match_json[key] = ""
            combined_data.append(match_json)
        return combined_data
    
    combined_data = []
    
    for i in range(max_length):
        match_json = {}
        for key in all_target_keys:
            found = False
            for element_id, content_list in all_matches:
                if element_id == key and i < len(content_list):
                    match_json[key] = content_list[i]
                    found = True
                    break
            if not found:
                match_json[key] = ""
        combined_data.append(match_json)
    
    return combined_data

def save_scraped_data(routine_name: str, scraped_data: dict):
    import os
    
    output_dir = "scraped-data"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    filename = f"{routine_name}_{timestamp}.json"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(scraped_data, f, indent=2, ensure_ascii=False)
    
    print(f"  Data saved to: {filepath}")
        
