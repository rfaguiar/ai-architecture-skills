---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

remove the circular dependency between orders and customers, without changing behavior

Input files: main.py, shop/__init__.py, shop/customers.py, shop/database.py, shop/notification.py, shop/orders.py, shop/reports.py, shop/stock.py, tests/__init__.py, tests/test_shop.py
