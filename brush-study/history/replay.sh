#!/bin/bash
set -euo pipefail
python3 inputs.py
g++ -O3 -std=c++17 cells.cpp -o cells
./cells test
./cells drydown
./cells wick
python3 finish.py
