# HR Portal API

A professional HR Management System built with Django and MongoDB (MongoEngine) for employee and HR personnel management, document handling, and analytics.

## Features

- **User Management**: Authentication and profile handling.
- **Employee & HR Management**: Distinct collections for Employees and HR staff.
- **Document Management**: 
  - Automated PDF Offer Letter generation with premium branding (Webflash IT Solution).
  - Support for multiple upload formats (Form-data, Base64/JSON, External URL).
  - Automated issue and expiry date logic.
- **Analytics**: Expiry alerts for documents (expiring within 30 days).

## Setup Instructions

### 1. Prerequisites
- Python 3.x
- MongoDB (Running on `localhost:27017`)

### 2. Installation
Clone the repository and install the dependencies:
```bash
pip install -r requirements.txt
```

### 3. Database Setup
The project uses MongoDB. Ensure your MongoDB service is running. The database name is `Hr_Portal`.

### 4. Running the Project
```bash
python manage.py runserver
```

## API Testing
For detailed API testing samples and payloads, refer to the [api_samples.md](.gemini/antigravity/brain/61480629-d388-499c-8a48-8602b4e971bf/api_samples.md) or use the documentation provided.

## Authors
Created as part of the Webflash IT Solution HR Portal project.
