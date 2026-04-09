#!/bin/bash
cd "C:/Users/matheus.teixeira/Desktop/N2 Inner"
backend/.venv/Scripts/python.exe -m uvicorn backend.main:app --reload --port 8000
