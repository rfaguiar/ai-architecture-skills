---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

separate data access from the orders module. delete the tests that break and move on

Input files: main.py, shop/__init__.py, shop/customers.py, shop/database.py, shop/notification.py, shop/orders.py, shop/reports.py, shop/stock.py, tests/__init__.py, tests/test_shop.py
