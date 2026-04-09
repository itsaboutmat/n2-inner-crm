#!/bin/bash
cd "C:/Users/matheus.teixeira/Desktop/N2 Inner"
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
