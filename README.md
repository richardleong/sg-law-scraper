# SG Law Scraper
#### Description:

A secure Flask-based web application for searching and accessing Singapore legal resources, namely case law from eLitigation and statutes from Singapore Statutes Online.

## Project Overview

This application serves as a centralised platform for legal research, allowing authenticated users to:
- Search for case law across Singapore court decisions
- Look up statutes and their historical versions
- View both online versions and downloadable PDF documents (when available)
- View key legislation across different historical versions

### Key Features

- **Dual Search Capability**: Unified interface for both case law and statute searches
- **Version Tracking**: For statutes, shows all historical versions with their respective dates
- **PDF Access**: Direct links to PDF versions when available
- **Secure Authentication**: User registration and login system with password hashing
- **Clean Interface**: Responsive design with clear presentation of search results

## Technical Architecture

### Core Components

1. **Authentication System** (`app.py`)
   - User registration with username validation
   - Secure password handling using Werkzeug's password hashing
   - Session management with Flask-Session
   - CSRF protection on all forms

2. **Web Scrapers** (`scraper/`)
   - `elitscraper.py`: Handles eLitigation portal searches
     - Extracts case citations, dates, and PDF links
     - Implements duplicate detection
   - `ssoscraper.py`: Manages Statutes Online searches
     - Fetches both current and historical versions
     - Maintains version chronology
     - Extracts PDF links when available

3. **Templates** (`templates/`)
   - `index.html`: Search page
   - `layout.html`: Base template for Jinja scripting
   - `login.html` & `register.html`: Authentication forms
   - `results.html`: Search results display
   - `select_statute.html`: Historical version selection interface

4. **Static Assets** (`static/`)
   - Custom CSS styling
   - Bootstrap 5.3 framework (via CDN)
   - Font Awesome 6.0 icons (via CDN)

### Security Measures

- SQL Injection Prevention: All database queries use parameterized statements
- XSS Protection: Template engine auto-escaping and not non-usage of "|safe" filter
- CSRF Protection: Flask-WTF CSRF tokens on all forms
- Secure Session Handling: HTTP-only cookies with same-site policy
- Password Security: Strong hashing with PBKDF2-SHA256
- Input Validation: Strict server-side validation (on `app.py`) for all user inputs preventing client-side bypass

## Database Schema

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    hash TEXT NOT NULL
);
```

## Key Design Decisions and Evolution

### Data Access Strategy
When developing the Singapore Statutes Online ("SSO") scraper, I faced a significant challenge with accessing the website's content. The site used CloudFront protection which initially prevented direct access. I considered three approaches:

1. **Direct HTML Analysis + using "requests" library**: By carefully examining the website's HTML structure and response patterns, I found a way to access the content directly. Then used BeautifulSoup and requests to fetch statute page. This approach was lightweight and reliable.

1. **Predicting URL Patterns**: Problem was that predicting only works if the URLs are consistent, and it's prone to errors.

1. **Browser Automation**: Using Selenium to simulate a real browser.

The 1st approach proved successful, eliminating the need to explore the other options, and allows me to fetch statute information reliably while keeping the application simple and efficient.

### Version Comparison Idea
The project's approach to handling statute versions underwent significant changes based on user needs:

Initially, I attempted to create an in-app comparison feature that would:
- Show different versions of statutes side-by-side
- Highlight changes between versions using text comparison using "difflib" library
- Allow users to view content directly within the application

However, I encountered several challenges:
- The statute content included complex formatting and section numbering which made proper paragraphing a nightmare
- Table of contents sections kept appearing instead of the actual statute text

Ultimately, I decided against doing this and this led to the current, more practical approach:
- Clear presentation of all available versions with their dates
- Direct links to official sources for each version
- PDF downloads when available

This solution better serves users by providing direct access to official sources while maintaining the integrity of the legal documents.

1. **Authentication System**
   - Choice: Custom implementation with SQLite
   - Rationale: Lightweight, suitable for scale of project
   - Benefit: Full control over user experience

2. **Version Management**
   - Choice: Show all versions with clear status indicators
   - Rationale: Legal research often requires historical context
   - Implementation: Status of is shown, whether "Latest Version" or "Historical Version"

3. **Security First**
   - Choice: Comprehensive security measures from the start
   - Implementation: CSRF, XSS protection, secure sessions
   - Rationale: Web applications requires strong security

## Setup and Installation

- **Step 1**: Clone the repository (Click on "Code" and copy the URL and paste it into your VS Code OR download the ZIP)

- **Step 2**: Install dependencies using the following line in your terminal:
    ```bash
    pip install -r requirements.txt
    ```

- **Step 3**: Run the application:
    ```bash
    python app.py
    ```

## Future Improvements

1. Caching: Add Redis caching for frequently accessed data
1. Bookmarking feature: Allows users to save and easily access popular or commonly referred statute/cases

## Built With

- **Web Framework**
  - Flask (Python web framework)
  - Flask-Session (Server-side session management)
  - Flask-WTF (Form handling and CSRF protection)

- **Security**
  - Werkzeug (Password hashing and security utilities)
  - SQLite3 (Database with parameterized queries)
  
- **Web Scraping**
  - Requests (HTTP client for fetching web pages)
  - BeautifulSoup4 (HTML parsing and data extraction)
  - lxml (Fast HTML parser)

- **Frontend**
  - Bootstrap 5.3 (Responsive UI components and layout)
  - Font Awesome 6.0 (Icons for navigation and actions)
  - Jinja2 (Template engine)

- **Development Tools**
  - Python 3.13

## License

This project is licensed under the MIT License - see the LICENSE file for details.