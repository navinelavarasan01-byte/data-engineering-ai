# Retail Data Engineering Platform – API Documentation

## 1. Overview

The Retail Data Engineering Platform provides REST APIs for accessing retail sales, inventory and employee attendance analytics.

- Framework: FastAPI
- Database: MySQL
- API Documentation: Swagger / OpenAPI
- Validation: Pydantic
- Testing: Pytest

## 2. Start the API

From the project root:

```bash
uvicorn api.main:app --reload
