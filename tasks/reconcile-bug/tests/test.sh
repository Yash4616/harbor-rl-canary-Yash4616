#!/bin/bash

# -I -S: ignore PYTHON* variables, user site-packages, .pth files and sitecustomize.
exec /usr/local/bin/python3 -I -S /tests/verify.py
