# E-commerce Order Management System (OMS)

## Overview
This project implements a distributed, saga-based Order Management System with:
- Inventory reservation using Redis and Lua
- Payment simulation and rollback
- Order state machine with audit logs
- Flask REST API endpoints
- Celery tasks for timeout handling and reconciliation
- Idempotency support

## Setup
1. Install dependencies:
```bash
pip install -r requirements.txt