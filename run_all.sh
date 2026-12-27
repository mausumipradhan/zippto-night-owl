#!/bin/sh
set -e
for s in clean answers economics experiment scenarios charts report; do python src/$s.py; done
